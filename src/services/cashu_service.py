import asyncio
import os
import re
from decimal import ROUND_UP, Decimal

from bip32 import BIP32
from cashu.core.base import MintQuote
from cashu.wallet.wallet import Wallet
from mnemonic import Mnemonic

from config import settings
from src.models.wallet import DepositRequest, PaymentResult, WalletBalance


class CashuService:
    """Manages Cashu wallet operations: deposits, payments, and balance."""

    def __init__(self):
        self._wallet: Wallet | None = None
        self._lock = asyncio.Lock()

    async def _init_wallet(self) -> None:
        os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)

        self._wallet = Wallet(
            url=settings.MINT_URL, db=settings.DB_PATH, name="agent_wallet"
        )
        await self._wallet._migrate_database()

        mnemo = Mnemonic("english")
        mnemonic = settings.CASHU_MNEMONIC or mnemo.generate(strength=128)
        self._wallet.bip32 = BIP32.from_seed(mnemo.to_seed(mnemonic))

        await self._wallet.load_mint()
        await self._wallet.load_proofs(reload=True)

    async def _ensure_wallet(self) -> Wallet:
        if not self._wallet:
            await self._init_wallet()
        await self._wallet.load_proofs(reload=True)
        return self._wallet

    def _to_sats(self, val) -> int:
        """Convert Cashu Amount/msat to sats."""
        if hasattr(val, "msat"):
            return max(1, (int(val.msat) + 999) // 1000)
        if hasattr(val, "amount"):
            return int(val.amount)
        return int(val)

    def _parse_bolt11_amount(self, invoice: str) -> int | None:
        """Extract amount from BOLT11 invoice prefix."""
        m = re.match(r"^lnbc(\d+)([munp]?)", invoice.lower())
        if not m:
            return None

        num, unit = m.groups()
        multipliers = {"": 1e8, "m": 1e5, "u": 100, "n": 0.1, "p": 0.01}
        if unit not in multipliers:
            return None

        sats = Decimal(num) * Decimal(str(multipliers[unit]))
        return max(1, int(sats.quantize(Decimal("1"), rounding=ROUND_UP)))

    async def get_balance(self) -> WalletBalance:
        wallet = await self._ensure_wallet()
        return WalletBalance(
            balance_sats=self._to_sats(wallet.balance), mint_url=settings.MINT_URL
        )

    async def create_deposit(self, amount: int) -> DepositRequest:
        wallet = await self._ensure_wallet()
        quote: MintQuote = await wallet.request_mint(amount)
        return DepositRequest(
            invoice=str(quote.request), quote_id=str(quote.quote), amount_sats=amount
        )

    async def verify_deposit(self, quote_id: str, amount: int) -> bool:
        wallet = await self._ensure_wallet()
        try:
            await wallet.mint(amount, quote_id=quote_id)
            return True
        except Exception:
            return False

    async def pay_invoice(self, invoice: str) -> PaymentResult:
        wallet = await self._ensure_wallet()

        async with self._lock:
            try:
                await wallet.load_proofs(reload=True)
                quote = await wallet.melt_quote(invoice)

                amount = self._parse_bolt11_amount(invoice) or self._to_sats(
                    getattr(quote, "amount", 0)
                )
                fee = self._to_sats(getattr(quote, "fee_reserve", 0))
                total_needed = amount + fee
                balance = (await self.get_balance()).balance_sats

                if not amount:
                    return PaymentResult(
                        success=False, message="Invalid invoice amount."
                    )

                if balance < total_needed:
                    return PaymentResult(
                        success=False,
                        amount_sats=amount,
                        fee_reserve_sats=fee,
                        total_needed_sats=total_needed,
                        message=f"Insufficient funds. Need {total_needed}, have {balance} sats.",
                    )

                result = await wallet.melt(wallet.proofs, invoice, fee, quote.quote)
                is_paid = getattr(result, "paid", False) or getattr(
                    result, "success", False
                )

                return PaymentResult(
                    success=is_paid,
                    amount_sats=amount,
                    fee_reserve_sats=fee,
                    total_needed_sats=total_needed,
                    message="Payment successful." if is_paid else "Payment failed.",
                    preimage=str(getattr(result, "preimage", None))
                    if is_paid
                    else None,
                )

            except Exception as e:
                return PaymentResult(success=False, message=f"Payment error: {e}")

    async def quote_payment(self, invoice: str) -> dict:
        wallet = await self._ensure_wallet()

        try:
            quote = await wallet.melt_quote(invoice)
        except Exception as e:
            return {"status": "error", "msg": f"Quote failed: {e}"}

        amount = self._parse_bolt11_amount(invoice) or self._to_sats(
            getattr(quote, "amount", 0)
        )
        fee = self._to_sats(getattr(quote, "fee_reserve", 0))

        if not amount:
            return {"status": "error", "msg": "Invalid invoice amount."}

        return {
            "status": "quoted",
            "invoice": invoice,
            "amount_sats": amount,
            "fee_reserve_sats": fee,
            "total_needed_sats": amount + fee,
            "balance_sats": (await self.get_balance()).balance_sats,
        }
