from mnemonic import Mnemonic

def generate_new_mnemonic():
    mnemo = Mnemonic("english")
    words = mnemo.generate(strength=128)
    print("\n✅ SEU NOVO MNEMONIC (Copie e salve no .env):")
    print("---------------------------------------------------")
    print(f'CASHU_MNEMONIC="{words}"')
    print("---------------------------------------------------\n")

if __name__ == "__main__":
    generate_new_mnemonic()
