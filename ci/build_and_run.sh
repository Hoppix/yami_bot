#!/bin/bash

set -e
set -u
set -o pipefail
set -x

sudo docker build -t yami_bot .
sudo docker run -d --env-file .env -v /tmp/yami/db:/tmp/yami/db -v /tmp/yami/commands:/tmp/yami/commands yami_bot

