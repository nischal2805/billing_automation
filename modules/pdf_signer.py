from typing import Optional

from pyhanko.sign import signers, fields
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter


def sign_pdf(input_path: str, output_path: str, cert_path: str, password: Optional[str]) -> str:
    if not password:
        raise ValueError("Certificate password is missing")

    signer = signers.SimpleSigner.load_pkcs12(cert_path, passphrase=password.encode())

    with open(input_path, "rb") as input_file:
        writer = IncrementalPdfFileWriter(input_file)
        sig_field = fields.SigFieldSpec(sig_field_name="Signature1", box=(400, 50, 550, 120))
        pdf_signer = signers.PdfSigner(
            signers.PdfSignatureMetadata(field_name="Signature1"),
            signer=signer,
            new_field_spec=sig_field,
        )
        with open(output_path, "wb") as output_file:
            pdf_signer.sign_pdf(writer, output=output_file)

    return output_path
