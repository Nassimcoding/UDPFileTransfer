import socket
import argparse
import os
import time

BUFFER_SIZE = 1024
PORT = 17520
TIMEOUT = 1  # 秒

def server(save_path):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('', PORT))
    sock.settimeout(TIMEOUT)
    print(f"[SERVER] Listening on port {PORT}...")

    received_chunks = {}
    expected_seq = 0

    while True:
        try:
            data, addr = sock.recvfrom(BUFFER_SIZE + 10)
            if not data:
                continue
            seq = int.from_bytes(data[:4], 'big')
            chunk = data[4:]
            sock.sendto(seq.to_bytes(4, 'big'), addr)  # 發送 ACK
            if chunk == b'EOF':
                break
            received_chunks[seq] = chunk
            print(f"[SERVER] Received seq {seq} ({len(chunk)} bytes) from {addr}")
        except socket.timeout:
            continue

    # 將收到的資料按序組合
    with open(save_path, 'wb') as f:
        for i in sorted(received_chunks.keys()):
            f.write(received_chunks[i])
    print(f"[SERVER] File saved to {save_path}")

def client(server_ip, filename):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(TIMEOUT)

    filesize = os.path.getsize(filename)
    print(f"[CLIENT] Sending {filename} ({filesize} bytes) to {server_ip}:{PORT}")

    seq = 0
    with open(filename, 'rb') as f:
        while True:
            chunk = f.read(BUFFER_SIZE)
            if not chunk:
                break

            while True:
                sock.sendto(seq.to_bytes(4, 'big') + chunk, (server_ip, PORT))
                try:
                    ack, _ = sock.recvfrom(4)
                    ack_seq = int.from_bytes(ack, 'big')
                    if ack_seq == seq:
                        break  # ACK 正確收到，下一個序號
                except socket.timeout:
                    print(f"[CLIENT] Timeout seq {seq}, retrying...")
            seq += 1

    # 發送 EOF
    while True:
        sock.sendto(seq.to_bytes(4, 'big') + b'EOF', (server_ip, PORT))
        try:
            ack, _ = sock.recvfrom(4)
            if int.from_bytes(ack, 'big') == seq:
                break
        except socket.timeout:
            continue

    print("[CLIENT] File sent successfully!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reliable UDP File Transfer")
    parser.add_argument('--mode', choices=['server','client'], required=True)
    parser.add_argument('--file', help='File to send (client mode) / Save as (server mode)')
    parser.add_argument('--host', help='Server IP (client mode)')
    args = parser.parse_args()

    if args.mode == 'server':
        if not args.file:
            print("Please provide --file to save as")
        else:
            server(args.file)
    else:
        if not args.file or not args.host:
            print("Please provide --file and --host to send")
        else:
            client(args.host, args.file)
