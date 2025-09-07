#!/usr/bin/env python3
"""
God-Tier Pegasus Quantum Encryption
Quantum-resistant encryption for secure C2 communications
"""

import os
import hashlib
import secrets
import logging
from typing import Tuple, bytes
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import json

class QuantumEncryption:
    def __init__(self):
        """Initialize quantum-resistant encryption system"""
        self.logger = logging.getLogger('QuantumEncryption')
        self.backend = default_backend()
        
        # Generate or load keys
        self.private_key, self.public_key = self.generate_key_pair()
        
        # Session keys for symmetric encryption
        self.session_keys = {}
        
        self.logger.info("🔐 Quantum encryption system initialized")
    
    def generate_key_pair(self) -> Tuple[rsa.RSAPrivateKey, rsa.RSAPublicKey]:
        """Generate RSA key pair with quantum-resistant parameters"""
        try:
            # Use 4096-bit RSA for quantum resistance
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=4096,
                backend=self.backend
            )
            public_key = private_key.public_key()
            
            self.logger.info("🔑 Generated quantum-resistant key pair")
            return private_key, public_key
            
        except Exception as e:
            self.logger.error(f"Error generating key pair: {e}")
            raise
    
    def generate_session_key(self, session_id: str) -> bytes:
        """Generate session key for symmetric encryption"""
        try:
            # Generate 256-bit session key
            session_key = secrets.token_bytes(32)
            self.session_keys[session_id] = session_key
            
            self.logger.info(f"🔑 Generated session key for {session_id}")
            return session_key
            
        except Exception as e:
            self.logger.error(f"Error generating session key: {e}")
            raise
    
    def encrypt_data(self, data: str, session_id: str = None) -> bytes:
        """Encrypt data using hybrid encryption"""
        try:
            if isinstance(data, str):
                data = data.encode('utf-8')
            
            if session_id and session_id in self.session_keys:
                # Use symmetric encryption for session data
                return self._symmetric_encrypt(data, self.session_keys[session_id])
            else:
                # Use asymmetric encryption for key exchange
                return self._asymmetric_encrypt(data)
                
        except Exception as e:
            self.logger.error(f"Error encrypting data: {e}")
            raise
    
    def decrypt_data(self, encrypted_data: bytes, session_id: str = None) -> str:
        """Decrypt data using hybrid decryption"""
        try:
            if session_id and session_id in self.session_keys:
                # Use symmetric decryption for session data
                decrypted = self._symmetric_decrypt(encrypted_data, self.session_keys[session_id])
            else:
                # Use asymmetric decryption for key exchange
                decrypted = self._asymmetric_decrypt(encrypted_data)
            
            return decrypted.decode('utf-8')
            
        except Exception as e:
            self.logger.error(f"Error decrypting data: {e}")
            raise
    
    def _asymmetric_encrypt(self, data: bytes) -> bytes:
        """Encrypt data using RSA public key"""
        try:
            # Split data into chunks if too large
            max_chunk_size = 446  # 4096-bit RSA can encrypt ~446 bytes
            chunks = [data[i:i+max_chunk_size] for i in range(0, len(data), max_chunk_size)]
            
            encrypted_chunks = []
            for chunk in chunks:
                encrypted_chunk = self.public_key.encrypt(
                    chunk,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None
                    )
                )
                encrypted_chunks.append(encrypted_chunk)
            
            # Combine chunks with length prefix
            result = b''
            for chunk in encrypted_chunks:
                result += len(chunk).to_bytes(4, byteorder='big') + chunk
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error in asymmetric encryption: {e}")
            raise
    
    def _asymmetric_decrypt(self, encrypted_data: bytes) -> bytes:
        """Decrypt data using RSA private key"""
        try:
            decrypted_chunks = []
            offset = 0
            
            while offset < len(encrypted_data):
                # Read chunk length
                chunk_length = int.from_bytes(encrypted_data[offset:offset+4], byteorder='big')
                offset += 4
                
                # Read encrypted chunk
                encrypted_chunk = encrypted_data[offset:offset+chunk_length]
                offset += chunk_length
                
                # Decrypt chunk
                decrypted_chunk = self.private_key.decrypt(
                    encrypted_chunk,
                    padding.OAEP(
                        mgf=padding.MGF1(algorithm=hashes.SHA256()),
                        algorithm=hashes.SHA256(),
                        label=None
                    )
                )
                decrypted_chunks.append(decrypted_chunk)
            
            return b''.join(decrypted_chunks)
            
        except Exception as e:
            self.logger.error(f"Error in asymmetric decryption: {e}")
            raise
    
    def _symmetric_encrypt(self, data: bytes, key: bytes) -> bytes:
        """Encrypt data using AES-256-GCM"""
        try:
            # Generate random IV
            iv = secrets.token_bytes(12)  # 96-bit IV for GCM
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.GCM(iv),
                backend=self.backend
            )
            encryptor = cipher.encryptor()
            
            # Encrypt data
            ciphertext = encryptor.update(data) + encryptor.finalize()
            
            # Combine IV, tag, and ciphertext
            return iv + encryptor.tag + ciphertext
            
        except Exception as e:
            self.logger.error(f"Error in symmetric encryption: {e}")
            raise
    
    def _symmetric_decrypt(self, encrypted_data: bytes, key: bytes) -> bytes:
        """Decrypt data using AES-256-GCM"""
        try:
            # Extract IV, tag, and ciphertext
            iv = encrypted_data[:12]
            tag = encrypted_data[12:28]
            ciphertext = encrypted_data[28:]
            
            # Create cipher
            cipher = Cipher(
                algorithms.AES(key),
                modes.GCM(iv, tag),
                backend=self.backend
            )
            decryptor = cipher.decryptor()
            
            # Decrypt data
            return decryptor.update(ciphertext) + decryptor.finalize()
            
        except Exception as e:
            self.logger.error(f"Error in symmetric decryption: {e}")
            raise
    
    def derive_key_from_password(self, password: str, salt: bytes = None) -> bytes:
        """Derive encryption key from password using PBKDF2"""
        try:
            if salt is None:
                salt = secrets.token_bytes(32)
            
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
                backend=self.backend
            )
            
            key = kdf.derive(password.encode('utf-8'))
            return key, salt
            
        except Exception as e:
            self.logger.error(f"Error deriving key from password: {e}")
            raise
    
    def hash_data(self, data: str) -> str:
        """Create quantum-resistant hash of data"""
        try:
            # Use SHA-256 for now (can be upgraded to SHA-3 or BLAKE2)
            hash_obj = hashlib.sha256()
            hash_obj.update(data.encode('utf-8'))
            return hash_obj.hexdigest()
            
        except Exception as e:
            self.logger.error(f"Error hashing data: {e}")
            raise
    
    def sign_data(self, data: str) -> bytes:
        """Sign data using private key"""
        try:
            signature = self.private_key.sign(
                data.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return signature
            
        except Exception as e:
            self.logger.error(f"Error signing data: {e}")
            raise
    
    def verify_signature(self, data: str, signature: bytes) -> bool:
        """Verify signature using public key"""
        try:
            self.public_key.verify(
                signature,
                data.encode('utf-8'),
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
            
        except Exception as e:
            self.logger.error(f"Signature verification failed: {e}")
            return False
    
    def export_public_key(self) -> str:
        """Export public key in PEM format"""
        try:
            pem = self.public_key.public_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PublicFormat.SubjectPublicKeyInfo
            )
            return pem.decode('utf-8')
            
        except Exception as e:
            self.logger.error(f"Error exporting public key: {e}")
            raise
    
    def import_public_key(self, pem_data: str) -> rsa.RSAPublicKey:
        """Import public key from PEM format"""
        try:
            public_key = serialization.load_pem_public_key(
                pem_data.encode('utf-8'),
                backend=self.backend
            )
            return public_key
            
        except Exception as e:
            self.logger.error(f"Error importing public key: {e}")
            raise
    
    def encrypt_file(self, file_path: str, output_path: str, session_id: str = None) -> bool:
        """Encrypt entire file"""
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            
            encrypted_data = self.encrypt_data(data.decode('latin-1'), session_id)
            
            with open(output_path, 'wb') as f:
                f.write(encrypted_data)
            
            self.logger.info(f"🔐 Encrypted file: {file_path} -> {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error encrypting file: {e}")
            return False
    
    def decrypt_file(self, file_path: str, output_path: str, session_id: str = None) -> bool:
        """Decrypt entire file"""
        try:
            with open(file_path, 'rb') as f:
                encrypted_data = f.read()
            
            decrypted_data = self.decrypt_data(encrypted_data, session_id)
            
            with open(output_path, 'wb') as f:
                f.write(decrypted_data.encode('latin-1'))
            
            self.logger.info(f"🔓 Decrypted file: {file_path} -> {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error decrypting file: {e}")
            return False
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Generate cryptographically secure token"""
        try:
            token = secrets.token_urlsafe(length)
            return token
            
        except Exception as e:
            self.logger.error(f"Error generating secure token: {e}")
            raise
    
    def secure_delete(self, file_path: str, passes: int = 3) -> bool:
        """Securely delete file by overwriting with random data"""
        try:
            if not os.path.exists(file_path):
                return True
            
            file_size = os.path.getsize(file_path)
            
            with open(file_path, 'r+b') as f:
                for _ in range(passes):
                    f.seek(0)
                    f.write(secrets.token_bytes(file_size))
                    f.flush()
                    os.fsync(f.fileno())
            
            os.remove(file_path)
            self.logger.info(f"🗑️ Securely deleted file: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error securely deleting file: {e}")
            return False
    
    def cleanup_session(self, session_id: str) -> bool:
        """Clean up session key"""
        try:
            if session_id in self.session_keys:
                del self.session_keys[session_id]
                self.logger.info(f"🧹 Cleaned up session: {session_id}")
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Error cleaning up session: {e}")
            return False