#!/bin/bash
source ../venv/bin/activate
pip install requirements.txt
alembic upgrade head
service douxcemoman-backend stop
service douxcemoman-backend start
