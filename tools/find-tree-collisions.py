#!/usr/bin/env python3

"""

"""

import argparse
import dns.zone
import sys
import hashlib
import struct
import resource
import random

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('-o', '--origin', required=True)
parser.add_argument('-d', '--debug', action='store_true')
args = parser.parse_args()

origin = None

def digest_rrsets(name,rdataset_list):
    """
    Calculate hash over a LIST of RRsets.  A list is used here because
    dnspython won't put RRSIGs with different typecovered in a single
    rdataset.
    """

    def rdata_sorter(rdata):
        return rdata.to_digestable(origin=origin)

    hashing = hashlib.sha384()
    if args.debug:
        print(f'digest_rrsets: name={name}, type={rdataset_list[0].rdtype}, class={rdataset_list[0].rdclass}, ttl={rdataset_list[0].ttl}')
    wire_name = name.canonicalize().to_wire()
    for rdataset in rdataset_list:
        wire_set = struct.pack('!HHI', rdataset.rdtype, rdataset.rdclass, rdataset.ttl)
        for rdata in sorted(rdataset, key=rdata_sorter):
            wire_rr = rdata.to_digestable(origin=origin)
            hashing.update(wire_name)
            hashing.update(wire_set)
            hashing.update(struct.pack('!H', len(wire_rr)))
            hashing.update(wire_rr)
    return hashing.digest()

def main():
    """
    1. Load zone file from stdin
    2. Assemble RRsets
    3. Populate ZONEMD structure
    4. Calculate ZONEMD hash
    """
    global origin

    print ("")
    print (f"Load {args.origin} zone")
    print ("====================================================================================================")
    zone = dns.zone.from_file(sys.stdin, origin=args.origin, check_origin=True)
    origin = zone.origin

    def rdataset_sorter(rdataset):
        wire_rdata = rdataset[0].to_digestable(origin=origin)
        return (rdataset.rdtype, wire_rdata)

    # iterate over zone data and make insertions
    # to zonemd structure
    #
    print ("")
    print ("Assemble RRsets")
    print ("====================================================================================================")
    my_rdatasets = {}
    for name in sorted(zone.keys()):
        name = name.derelativize(origin)
        if name not in my_rdatasets:
            my_rdatasets[name] = {}
        for rdataset in sorted(zone.find_node(name).rdatasets, key=rdataset_sorter):
            if name == origin:
                if rdataset.rdtype == dns.rdatatype.ZONEMD:
                    continue
                if rdataset.rdtype == dns.rdatatype.RRSIG and rdataset.covers == dns.rdatatype.ZONEMD:
                    continue
            if rdataset.rdtype not in my_rdatasets[name]:
                my_rdatasets[name][rdataset.rdtype] = []
            my_rdatasets[name][rdataset.rdtype].append(rdataset)


    mtree = {}

    #
    #
    for name in my_rdatasets:
        for type in my_rdatasets[name]:
            rdataset_list = my_rdatasets[name][type]
            rawdigest = digest_rrsets(name, rdataset_list)
            (B1,B2) = struct.unpack('BB', rawdigest[0:2])       # get level 1,2 branch points
            print(f'{B1:3} -> {B2:3} -> {name}/{type}')
            print(rawdigest.hex())

            for r in rdataset_list:
                if args.debug:
                    print(f'zonemd_insert_rrsets: {r}')
            if args.debug:
                print(f'zonemd_insert_rrsets: {name} {rdataset_list}')
                print(f'   -> {rawdigest.hex()}')
                print(f'   -> path {B1,B2}')

            if not B1 in mtree:
                mtree[B1] = {}
            if not B2 in mtree[B1]:
                mtree[B1][B2] = []
            mtree[B1][B2].append(rdataset_list)

    #print(mtree)
    print('')
    name = None

    """
    Find some TTLs that give merkle node collisions
    """

    while True:
        ttl = random.randint(60, 86400)
        name = f'same-level-1.{origin}'
        owner = dns.name.from_text(name)
        txtdata = '"level-1 inner node collision"'
        candidate = dns.rrset.from_text(name, ttl, 'IN', 'TXT', txtdata)
        rawdigest = digest_rrsets(owner, [candidate])
        (B1,B2) = struct.unpack('BB', rawdigest[0:2])       # get level 1,2 branch points
        if B1 not in mtree:
            continue
        print(f'{B1:3} -> {B2:3} -> {candidate}')
        print(rawdigest.hex())
        break

    while True:
        ttl = random.randint(60, 86400)
        name = f'same-level-2.{origin}'
        owner = dns.name.from_text(name)
        txtdata = '"level-2 inner node collision"'
        candidate = dns.rrset.from_text(name, ttl, 'IN', 'TXT', txtdata)
        rawdigest = digest_rrsets(owner, [candidate])
        (B1,B2) = struct.unpack('BB', rawdigest[0:2])       # get level 1,2 branch points
        if B1 not in mtree:
            continue
        if B2 not in mtree[B1]:
            continue
        print(f'{B1:3} -> {B2:3} -> {candidate}')
        print(rawdigest.hex())
        break

if __name__ == "__main__":
    main()
