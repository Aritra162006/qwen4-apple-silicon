#!/bin/bash
set -eu
cd "$(dirname "$0")"
./mac contexts
./mac reason --compare
