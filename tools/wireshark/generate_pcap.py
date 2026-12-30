#!/usr/bin/env python3
# SPDX-License-Identifier: CC-BY-4.0
"""Deterministic synthetic OGDP captures; only Python standard library."""
import argparse
import hashlib
import base64
from pathlib import Path
import struct
import zlib

HELLO = b"OGDP\x01"
DEVICE = (0xFF01, 1, 1)
ENGINE = (0xFF02, 1, 1)
BROADCAST = (0, 0, 0)
A, B = bytes([192, 0, 2, 10]), bytes([192, 0, 2, 20])
SPORT, DPORT = 51000, 51001
ETH = bytes.fromhex("0200000000020200000000010800")
ETH_REVERSE = bytes.fromhex("0200000000010200000000020800")


def frame(kind, seq, payload=b"", *, flags=0, dst=ENGINE, src=DEVICE, timestamp=0,
          length=None, version=1):
    header = struct.pack(">BBB6HH", version << 4 | kind, flags, seq, *dst, *src,
                         len(payload) if length is None else length)
    return header + timestamp.to_bytes(6, "big") + payload


def checksum(data):
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack(">%dH" % (len(data)//2), data))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff


def ipv4(payload, proto, reverse=False):
    src, dst = (B, A) if reverse else (A, B)
    hdr = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20+len(payload), 0,
                      0x4000, 64, proto, 0, src, dst)
    hdr = hdr[:10] + struct.pack(">H", checksum(hdr)) + hdr[12:]
    return (ETH_REVERSE if reverse else ETH) + hdr + payload


def udp(data):
    return ipv4(struct.pack(">HHHH", SPORT, DPORT, 8+len(data), 0)+data, 17)


def tcp(data, seq, ack, flags, reverse=False, dport=DPORT):
    src, dst = (B, A) if reverse else (A, B)
    s, d = (dport, SPORT) if reverse else (SPORT, dport)
    hdr = struct.pack(">HHIIHHHH", s, d, seq, ack, 0x5000|flags,
                      65535, 0, 0)
    segment = hdr+data
    check = checksum(src+dst+struct.pack(">BBH", 0, 6, len(segment))+segment)
    return ipv4(segment[:16]+struct.pack(">H", check)+segment[18:], 6, reverse)


class Stream:
    def __init__(self, port=DPORT):
        self.port = port
        self.seq, self.ack = 1001, 2001
        self.packets = [
            tcp(b"", 1000, 0, 2, dport=port),
            tcp(b"", 2000, 1001, 0x12, True, port),
            tcp(b"", 1001, 2001, 0x10, dport=port),
        ]

    def send(self, data, reverse=False):
        seq, ack = (self.ack, self.seq) if reverse else (self.seq, self.ack)
        self.packets.append(tcp(data, seq, ack, 0x18, reverse, self.port))
        if reverse:
            self.ack += len(data)
        else:
            self.seq += len(data)
        self.packets.append(tcp(b"", self.seq if reverse else self.ack,
                                self.ack if reverse else self.seq,
                                0x10, not reverse, self.port))
        return len(self.packets)-1  # 1-based packet number containing data


def write_pcap(path, packets):
    with path.open("wb") as out:
        out.write(struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 262144, 1))
        for i, packet in enumerate(packets):
            out.write(struct.pack("<IIII", 1700000000, i*1000,
                                  len(packet), len(packet)))
            out.write(packet)


def udp_vectors():
    h = bytes.fromhex
    values = [
        frame(1,0,h("1234567801"),dst=BROADCAST),
        frame(2,1,h("000200100011"),dst=BROADCAST),
        frame(3,2,h("00010012"),dst=BROADCAST),
        frame(4,3,h("001000fa")),
        frame(5,4,h("00100007")),
        frame(6,5,h("000700fa"),src=ENGINE,dst=DEVICE),
        frame(7,6,h("2a")),
        frame(8,7,h("000704")),
        frame(9,8),
        frame(10,9,h("01"),dst=BROADCAST),
        frame(11,10,h("001000070032")),
        frame(12,11,h("001002")),
        frame(13,12,h("000100001000000009")),
        frame(13,13,h("00010100000000")+b"123456789"),
        frame(13,14,h("00010200000009")+struct.pack(">I",zlib.crc32(b"123456789"))),
        frame(13,15,h("00010301")),
        frame(8,16,h("00010a00000004")),
        frame(15,17,b"\x01"),
        frame(5,18,h("000000070064"),dst=BROADCAST),
        frame(5,19,h("0001000703ff030004")),
        frame(5,20,h("00020007")),
        frame(2,21,h("00020010")),  # malformed
        frame(11,22,h("00100007")),
        frame(13,23,h("000109")),
        frame(4,24,h("0010"),length=4),
        frame(9,25)+b"x",
        frame(9,26,flags=0x80),
        frame(9,27,dst=(0,1,1)),
        frame(9,28,timestamp=1),
        frame(9,29,flags=1,dst=BROADCAST),
        frame(1,30,h("1234567801"),flags=2,src=BROADCAST),
        frame(4,31,h("0010")+b"x"*1423),  # oversized (1448)
        frame(1,32,h("12345678")),  # malformed exact length
        frame(9,33,version=2),
        frame(15,34,b"\0"),
        frame(4,35,h("0010")+b"x"*1422),  # exactly 1447
    ]
    return [udp(HELLO+v) for v in values]+[udp(b"NOT-OGDP"), udp(b"OGDP\x02bad")]


def tcp_vectors(split_hello):
    s = Stream()
    intro = frame(1,0,bytes.fromhex("1234567801"),dst=BROADCAST)
    req = frame(5,1,bytes.fromhex("00100007"))
    response = frame(6,0,bytes.fromhex("0007"),dst=DEVICE,src=ENGINE)
    if split_hello:
        s.send(HELLO[:2]); s.send(HELLO[2:])
    else:
        s.send(HELLO)
    s.send(intro[:10])
    s.send(intro[10:]+req[:24])
    s.send(req[24:]+frame(9,2)+frame(9,3))
    s.send(response, reverse=True)
    return s.packets


def websocket_vectors():
    s = Stream(80)
    key = b"dGhlIHNhbXBsZSBub25jZQ=="
    accept = base64.b64encode(hashlib.sha1(
        key+b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
    s.send(b"GET /ogdp HTTP/1.1\r\nHost: example.test\r\n"
           b"Upgrade: websocket\r\nConnection: Upgrade\r\n"
           b"Sec-WebSocket-Key: "+key+b"\r\nSec-WebSocket-Version: 13\r\n"
           b"Sec-WebSocket-Protocol: ogdp.v1\r\n\r\n")
    s.send(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n"
           b"Connection: Upgrade\r\nSec-WebSocket-Accept: "+accept+
           b"\r\nSec-WebSocket-Protocol: ogdp.v1\r\n\r\n", True)
    payload = frame(9,0)
    s.send(bytes([0x82,len(payload)])+payload, True)
    return s.packets


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    for name, packets in (
        ("ogdp_udp.pcap", udp_vectors()),
        ("ogdp_tcp.pcap", tcp_vectors(False)),
        ("ogdp_tcp_split.pcap", tcp_vectors(True)),
        ("ogdp_ws.pcap", websocket_vectors()),
    ):
        write_pcap(out/name, packets)
        print(f"{name}: {len(packets)} packets")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent/"captures")
    generate(parser.parse_args().output)
