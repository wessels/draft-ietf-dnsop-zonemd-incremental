#!/usr/bin/perl
use strict;
use warnings;
use Net::DNS;
use Digest;

# This script produces output that is currently used in the 'Worked
# Example' section of draft-ietf-dnsop-zonemd-incremental.  It outputs
# RRset serialization and leaf node hash values, but not Merkle tree
# inner nodes.
#
# The A and AAAA RRsets have been crafted so that they share one leaf
# node position.

my $rrsets = {};

while (<DATA>) {
	my $rr = Net::DNS::RR->new($_);
	#print $rr->plain, "\n";
	push (@{$rrsets->{$rr->name}->{$rr->type}}, $rr);
}

foreach my $owner (sort {$a cmp $b} keys %$rrsets) {
	foreach my $type (sort {Net::DNS::Parameters::typebyname($a) <=> Net::DNS::Parameters::typebyname($b)} keys %{$rrsets->{$owner}}) {
		my $D = Digest->new('SHA-384');
		foreach my $rr (sort {$a->rdata cmp $b->rdata} @{$rrsets->{$owner}->{$type}}) {
			$rr->canonical;
			printf "\n%s/%s RRset serialization:\n", $owner, $type;
			print uc(unpack('H*', $rr->canonical)), "\n";
			$D->add($rr->canonical);
		}
		printf "\n%s/%s RRset hash:\n", $owner, $type;
		print uc($D->hexdigest), "\n";
	}
}


__DATA__
example.com.  300  IN  SOA   mname.example.com. rname.example.com. 1 3600 7200 43200 300
example.com.   60  IN  NS    ns1.foo.example.
example.com.  300  IN  AAAA  2606:4700:10::8c1a:42e6
example.com.  300  IN  AAAA  2606:4700:10::692e:590a
example.com.  300  IN  A     192.168.16.185
