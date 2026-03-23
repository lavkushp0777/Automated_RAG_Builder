"""
Lightweight virus scan hook.

This is a placeholder that blocks obvious test strings (e.g., EICAR) and
lets you wire in a real AV engine later. Raise an HTTPException from callers
when a threat is detected.
"""

from fastapi import HTTPException, status


async def scan_bytes(content: bytes) -> None:
    """
    Scan uploaded bytes. Replace with real AV (ClamAV, VirusTotal, etc.).
    Currently blocks the EICAR test signature.
    """
    marker = b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE"
    if marker in content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload blocked: virus signature detected",
        )
