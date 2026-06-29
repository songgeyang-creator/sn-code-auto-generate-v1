# Project Conventions

1. This project is used to generate SN codes for sensors and demodulators.
2. The Python environment for this project is fixed to the conda environment `JS2`.
3. The Python interpreter path is:
   `/Users/cia10gs/miniforge3/envs/JS2/bin/python`
4. When running scripts, prefer:
   `/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py ...`
5. When running tests, prefer:
   `/Users/cia10gs/miniforge3/envs/JS2/bin/python -m pytest`
6. Do not create a new Python environment.
7. Do not use the system Python.
8. For the first version, use only the Python standard library as much as possible.
9. QR code content may only be the complete SN. Do not include matrix, customer information, robot number, or installation location.
