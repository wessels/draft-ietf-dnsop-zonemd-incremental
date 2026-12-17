#!/usr/bin/perl
use strict;
use warnings;
use File::Temp;

my $state = 0;
my $example_name = undef;
my $dir = undef;
my $fn = undef;	# zone file name
my $fh = undef;	# zone file handle

die "usage: $0 < draft.md\n" if -t STDIN;

#
# stdin is draft.md
#

while (<>) {
	if ($state == 0 && /^# Example Zones with Digests/) {
		# we're now in the appendix
		$state++;
	} elsif ($state == 1 && /^# /) {
		# we're now past the appendix
		last;
	} elsif ($state == 1 && /^## (.*)/) {
		# we're now in an example subsection
		$example_name = $1;
		$example_name =~ s/ /_/g;
		$example_name =~ tr/A-Z/a-z/;
		$state++;
	} elsif ($state == 2 && /^```$/) {
		# we're now in the zone file
		$dir = "Examples/$example_name";
		mkdir $dir unless -d $dir;
		($fh, $fn) = File::Temp::tempfile(DIR => $dir, UNLINK => 0) or die "$dir: $!";
		$state++;
	} elsif ($state == 3 && /^```$/) {
		# we're out of the zone file
		$fh->close;
		$fh = undef;
		#
		# assume first SOA record is for the apex
		#
		my $zn = `cat $fn | grep SOA | head -n 1 | awk '{print \$1}'`;
		die unless $zn;
		chomp($zn);
		$zn =~ s/\.$//;
		rename($fn, "$dir/$zn.zone") or die "$zn.zone: $!";
		$fn = "$dir/$zn.zone";
		#system "cat $fn";
		print "ldns-zone-digest -v -s 2 -h 1 $zn $fn\n";
		system "ldns-zone-digest -v -s 2 -h 1 $zn $fn";
		print "\n\n";
		$fn = undef;
		$dir = undef;
		$example_name = undef;
		$state = 1;
	} elsif ($state == 3) {
		$fh->print($_);
	}
}
