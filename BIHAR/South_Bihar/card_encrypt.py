def enc_card(card_data):
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import serialization, hashes
    import base64
    import os
    from cryptography.hazmat.backends import default_backend
    
    if not os.path.exists("private_key.pem") or not os.path.exists("public_key.pem"):
        print("[*] Generating RSA key pair...")
        
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )

        # Save private key
        with open("private_key.pem", "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))

        # Save public key
        public_key = private_key.public_key()
        with open("public_key.pem", "wb") as f:
            f.write(public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))

        print("[+] Keys saved as 'private_key.pem' and 'public_key.pem'\n")
    else:
        print("[*] Key files already exist. Using them.\n")


    # =======================
    # 2. Encrypt a Message
    # =======================

    # Load public key
    with open("public_key.pem", "r") as f:
        public_key = serialization.load_pem_public_key(f.read().encode('utf-8'),backend=default_backend())

    # Your plaintext message (e.g. payment info or token)
    message = b"This is a secret payment message from Manojit"

    # Encrypt with public key
    encrypted = public_key.encrypt(
        message,
        padding.PKCS1v15()
    )

    # Encode encrypted bytes to base64 (like Lyra does)
    encrypted_base64 = base64.b64encode(encrypted).decode()
    print("[+] Encrypted (base64):\n", encrypted_base64, "\n")


    # =======================
    # 3. Decrypt the Message
    # =======================

    # Load private key
    with open("private_key.pem", "r") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read().encode('utf-8'),
            password=None,backend=default_backend()
        )

    # Decode base64 to encrypted bytes
    encrypted_bytes = base64.b64decode(encrypted_base64)

    # Decrypt with private key
    decrypted = private_key.decrypt(
        encrypted_bytes,
        padding.PKCS1v15()
    )

    print("[+] Decrypted message:\n", decrypted.decode())
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import serialization, hashes
    import base64
    import os

    # ---------- 1. Generate RSA Keys ----------
    if not os.path.exists("private_key.pem") or not os.path.exists("public_key.pem"):
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public_key = private_key.public_key()

        with open("private_key.pem", "wb") as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.PKCS8,
                encryption_algorithm=serialization.NoEncryption()
            ))

        with open("public_key.pem", "wb") as f:
            f.write(public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            ))

    # ---------- 2. Load Keys ----------
    with open("private_key.pem", "r") as f:
        private_key = serialization.load_pem_private_key(f.read().encode('utf-8'), password=None, backend=default_backend())

    with open("public_key.pem", "r") as f:
        public_key = serialization.load_pem_public_key(f.read().encode('utf-8'),backend=default_backend())

    # ---------- 3. Encrypt Each Field ----------
    def encrypt_field(data: str) -> str:
        encrypted = public_key.encrypt(
            data.encode(),
            padding.PKCS1v15()
        )
        return base64.b64encode(encrypted).decode()

    card_data = {
        "card_num": "4611199357990228",
        "name_on_card": "KAUSHIK BASU",
        "exp_date": "10/30",
        "cvv": "580"
    }

    encrypted_fields = {k: encrypt_field(v) for k, v in card_data.items()}
    return encrypted_fields

    print("[ENCRYPTED FIELDS]")
    for k, v in encrypted_fields.items():
        print(f"{k}: {v}")

    # ---------- 4. Decrypt ----------
    def decrypt_field(encrypted_b64: str) -> str:
        decrypted = private_key.decrypt(
            base64.b64decode(encrypted_b64),
            padding.PKCS1v15()
        )
        return decrypted.decode()

    print("\n[DECRYPTED FIELDS]")
    for k, v in encrypted_fields.items():
        print(f"{k}: {decrypt_field(v)}")
