#!/usr/bin/env python3

"""
Reads RRs in presentation format on stdin and outputs a SHA384
digest of all of them.

It does not check that all RRs are part of a single RRset!
"""

import argparse
import dns.zone
import sys
import hashlib
import struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('-o', '--origin', required=True)
parser.add_argument('-d', '--debug', action='store_true')
args = parser.parse_args()

def main():
    rrsets = []
    for line in sys.stdin:
        rrlist = dns.zonefile.read_rrsets(line, rdclass=None, origin=args.origin)
        rrset = rrlist[0]
        if args.debug:
           print(rrset)
        rrsets.append(rrset)

    hashing = hashlib.sha384()
    wire_rrs = []
    for rrset in rrsets:
        wire_name = rrset.name.canonicalize().to_wire()
        wire_set = struct.pack('!HHI', rrset.rdtype, rrset.rdclass, rrset.ttl)
        for rdata in rrset.to_rdataset():
            if args.debug:
                print(rdata)
            wire_rr = rdata.to_digestable(origin=args.origin)
            wire_rrs.append(wire_rr)
    for wire_rr in sorted(wire_rrs):
        if args.debug:
            print(wire_rr)
        hashing.update(wire_name)
        hashing.update(wire_set)
        hashing.update(struct.pack('!H', len(wire_rr)))
        hashing.update(wire_rr)
    print(hashing.hexdigest())

main()
