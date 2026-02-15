#!/usr/bin/env python3
import argparse, time, binascii, codecs
import serial

def crc32_hex(data):
    return format(binascii.crc32(data) & 0xFFFFFFFF, '08x')

def parse_char(s):
    # interpret backslash escapes including \xNN
    if s == '':
        return b''
    # use unicode-escape to decode \n, \r, \t, \xNN, etc.
    try:
        decoded = codecs.decode(s, 'unicode_escape')
    except Exception:
        decoded = s
    # take first character of decoded string and return its byte value
    if decoded == '':
        return b''
    ch = decoded[0]
    return ch.encode('latin1', 'replace')

def make_payload(size, seed=0, fill_byte=None):
    if fill_byte is not None:
        return bytes([fill_byte[0]]) * size
    return bytes(( (i+seed) & 0xFF for i in range(size) ))

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--port', required=True)
    p.add_argument('--baud', type=int, default=115200)
    p.add_argument('--size', type=int, default=1024)
    p.add_argument('--wait', type=float, default=1.0, help='seconds to wait for response')
    p.add_argument('--seed', type=int, default=0)
    p.add_argument('--rtscts', action='store_true', help='enable RTS/CTS hardware flow control')
    p.add_argument('--dsrdtr', action='store_true', help='enable DSR/DTR hardware flow control')
    p.add_argument('--xonxoff', action='store_true', help='enable XON/XOFF software flow control')
    p.add_argument('--char', type=str, default=None, help=r"fill with single character or escape like '\n' or '\x00'")
    args = p.parse_args()

    fill_byte = None
    if args.char is not None:
        fill_byte = parse_char(args.char)
        if len(fill_byte) == 0:
            print("Warning: --char parsed to empty; payload will be empty bytes")
        else:
            print(f"Using fill byte: 0x{fill_byte[0]:02x} (from '{args.char}')")

    print(f"Port: {args.port}, Baud: {args.baud}, Size: {args.size}, Wait: {args.wait}s")
    print(f"Flow control -> RTS/CTS: {args.rtscts}, DSR/DTR: {args.dsrdtr}, XON/XOFF: {args.xonxoff}")

    s = serial.Serial(
        args.port,
        args.baud,
        timeout=0.1,
        rtscts=args.rtscts,
        dsrdtr=args.dsrdtr,
        xonxoff=args.xonxoff
    )
    try:
        payload = make_payload(args.size, seed=args.seed, fill_byte=fill_byte)
        sent = s.write(payload)
        s.flush()
        sent_crc = crc32_hex(payload)
        print(f"Sent bytes: {sent}")
        print(f"Sent CRC32: {sent_crc}")

        time.sleep(args.wait)

        received = bytearray()
        last = time.time()
        timeout_idle = 0.5
        while True:
            chunk = s.read(4096)
            if chunk:
                received.extend(chunk)
                last = time.time()
            else:
                if time.time() - last > timeout_idle:
                    break

        recv_len = len(received)
        recv_crc = crc32_hex(bytes(received)) if recv_len > 0 else None
        print(f"Received bytes: {recv_len}")
        print(f"Received CRC32: {recv_crc if recv_crc is not None else 'n/a (no data)'}")

        if recv_crc is None:
            print("CRC compare: n/a (no received data)")
        else:
            if recv_crc == sent_crc:
                print("CRC compare: OK (sent == received)")
            else:
                print("CRC compare: MISMATCH (sent != received)")
    finally:
        s.close()

if __name__ == '__main__':
    main()

