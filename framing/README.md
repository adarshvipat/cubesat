# framing/

HDLC framing and deframing, plus the G3RUH scrambler and NRZI line coding. On transmit this turns AX.25 frame bytes into a scrambled, NRZI-encoded bitstream (adding the CRC-16 FCS, bit stuffing and 0x7E flags). On receive it reverses those steps and checks the FCS. See [../spec.md](../spec.md) for exact parameters.
