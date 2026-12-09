"""Runs all test suites. Needs neither a Raspberry Pi nor a broker."""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for suite in ('test_noise_meter.py', 'test_noise_sniffer.py'):
    print(f'--- {suite}')
    runpy.run_path(os.path.join(HERE, suite), run_name='__main__')
print('ALL GREEN')
