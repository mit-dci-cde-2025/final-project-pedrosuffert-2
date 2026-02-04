from pydantic import BaseModel


class WalletBalance(BaseModel):
    balance_sats: int
    mint_url: str


class PaymentResult(BaseModel):
    success: bool
    message: str
    amount_sats: int | None = None
    fee_reserve_sats: int | None = None
    total_needed_sats: int | None = None
    preimage: str | None = None


class DepositRequest(BaseModel):
    invoice: str
    quote_id: str
    amount_sats: int
