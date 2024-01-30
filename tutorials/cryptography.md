# Cryptography

## How to encrypt a large file with Openssl

### General idea

From what is known from the person writing those lines (let's keep his identity private 😉);
what is needed to encrypt/decrypt large files is a AES key (symetric encryption).

However, this method in itself isn't secure thanks to the need to share the AES key with the encrypted file for our receiver to decrypt the file.

What we do here is to encrypt the AES key with a RSA public key (asymetric encryption); to be decrypted by our receiver with the corresponding RSA private key.

Now, the question you could ask yourself is "why not just use asymetric encryption then" ?

Really good question ! The reason is that RSA cannot deal with "large" data.

### Steps

**To encrypt**:

- Generate your RSA private key:
```sh
openssl genrsa -out private.pem 1024
```

- From your private RSA key, generate a public key:
```sh
openssl rsa -in private.pem -out public.pem -outform PEM -pubout 
```

- Generate a symmetric key
```sh
openssl rand -base64 32 > key.bin 
```

- Encrypt the large file using the symmetric key
```sh
openssl enc -aes-256-cbc -salt -in myLargeFile.xml -out myLargeFile.xml.enc -pass file:./key.bin
```

- Encrypt the symmetric key so you can safely send it to our receiver
```sh
openssl rsautl -encrypt -inkey public.pem -pubin -in key.bin -out key.bin.enc
```

- Destroy the un-encrypted symmetric key
```sh
shred -u key.bin
```

At this point, you send the encrypted symmetric key (key.bin.enc) and the encrypted large file (myLargeFile.xml.enc) to our receiver.

**To decrypt:**

- Decrypt the symmetric key with the private key
```sh
openssl rsautl -decrypt -inkey private.pem -in key.bin.enc -out key.bin
```

- Decrypt the file with the symmetric key
```sh
openssl enc -d -aes-256-cbc -in myLargeFile.xml.enc -out myLargeFile.xml -pass file:./key.bin
```


### Annnexe

[source_link](https://stackoverflow.com/questions/7143514/how-to-encrypt-a-large-file-in-openssl-using-public-key)

