#!/bin/sh
dkms remove -m batman-adv -v {{ software_versions.batman.version }} --all
dkms install -m batman-adv -v {{ software_versions.batman.version }} --force
