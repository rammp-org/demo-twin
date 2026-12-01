#!/usr/bin/env python3
"""Write a Fast DDS UDP-only profile for a pair of isolated simulation interfaces."""
import argparse
import ipaddress
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("bind", type=ipaddress.IPv4Address)
parser.add_argument("peer", type=ipaddress.IPv4Address)
parser.add_argument("out", type=Path)
args = parser.parse_args()
args.out.write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<profiles xmlns="http://www.eprosima.com/XMLSchemas/fastRTPS_Profiles">
  <transport_descriptors>
    <transport_descriptor>
      <transport_id>ws13-sim-udp</transport_id>
      <type>UDPv4</type>
      <interfaceWhiteList><address>{args.bind}</address></interfaceWhiteList>
      <maxInitialPeersRange>32</maxInitialPeersRange>
    </transport_descriptor>
  </transport_descriptors>
  <participant profile_name="ws13-sim" is_default_profile="true">
    <rtps>
      <useBuiltinTransports>false</useBuiltinTransports>
      <userTransports><transport_id>ws13-sim-udp</transport_id></userTransports>
      <builtin>
        <metatrafficUnicastLocatorList>
          <locator><udpv4><address>{args.bind}</address></udpv4></locator>
        </metatrafficUnicastLocatorList>
        <initialPeersList>
          <locator><udpv4><address>{args.bind}</address></udpv4></locator>
          <locator><udpv4><address>{args.peer}</address></udpv4></locator>
        </initialPeersList>
      </builtin>
    </rtps>
  </participant>
</profiles>
''')
