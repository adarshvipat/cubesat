# payload/

Code that builds the telemetry data to be sent: sample sensor readings packed into a payload, wrapped in an AX.25 frame (addresses, control, PID, info field) without the FCS. This is the input to the transmit chain and the expected output of the receive chain.
