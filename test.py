import hashlib

data="hello world"

byte_data=data.encode('utf-8')

hash_obj=hashlib.md5(byte_data)

hex_digest=hash_obj.hexdigest()

print(f"Original string: {data}")
print(f"MD5 hash: {hex_digest}")

int_digest=int(hex_digest,16)

print(f"Integer representation: {int_digest}")

print(12//8)
print(12%8)
print(1<<4)