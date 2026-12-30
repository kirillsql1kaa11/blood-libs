"""Read-only Linux backend, synthetic procfs/sysfs edge cases. Run: python3 qa/test_linux.py"""
import ctypes as C
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

C_FILE = Path(__file__).resolve().parents[1] / 'host' / 'sysinfo.c'
U64 = C.c_uint64
class Sample(C.Structure):
    _fields_ = [(k, U64) for k in 'arch threads ticks idle ram ram_avail disk disk_avail power charge'.split()]

@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux procfs/sysfs backend')
class Sysinfo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        td = tempfile.TemporaryDirectory(); cls.addClassCleanup(td.cleanup)
        folder = Path(td.name)
        wrapper = folder / 'wrapper.c'
        wrapper.write_text('''#include "sysinfo.c"
void cpu(const char *v, sample_t *o){parse_cpu(v,o);}
void mem(const char *path, sample_t *o){FILE *f=fopen(path,"r");if(f){parse_mem(f,o);fclose(f);}}
void power(const char *dir,sample_t *o){int fd=open(dir,O_RDONLY|O_DIRECTORY);o->charge=101;if(fd>=0)linux_power(fd,o);}
''')
        out = folder / 'fixture.so'
        subprocess.run([os.environ.get('CC','cc'), '-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC','-O2','-I',str(C_FILE.parent),str(wrapper),'-o',str(out)],check=True)
        cls.lib = C.CDLL(str(out))
        for name in ('cpu','mem','power'):
            func=getattr(cls.lib,name);func.argtypes=[C.c_char_p,C.POINTER(Sample)];func.restype=None
        cls.lib.blood_sysinfo_snapshot.argtypes=[C.c_uint32,C.c_char_p,U64,C.POINTER(Sample)]
        cls.lib.blood_sysinfo_snapshot.restype=C.c_uint32

    def test_cpu_aggregate_and_no_double_guest_count(self):
        for line,expected in [(b'cpu 10 5 7 28 2 3 4 1 77 88\n',(60,30)),(b'cpu 1 2 3 4\n',(10,4)),(b'cpu0 1 2 3 4',(0,0)),(b'cpu 1 2 -3 4',(0,0)),(b'cpu 1 2 3 4g',(0,0)),(b'cpu 18446744073709551615 0 0 2',(0,0))]:
            with self.subTest(line=line):
                s=Sample();self.lib.cpu(line,C.byref(s));self.assertEqual((s.ticks,s.idle),expected)

    def test_available_ram_not_free_and_scale_once(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'meminfo'
            for txt,expected in [('MemFree: 1 kB\nMemTotal: 10485760 kB\nMemAvailable: 4 kB\n',(10737418240,4096)),('MemAvailable: 0 kB\nMemTotal: 1024 kB\n',(1048576,0)),('MemTotal: 32 kB\nMemFree: 1 kB',(0,0)),('MemTotal: 32 mB\nMemAvailable: 1 kB',(0,0)),('MemTotal: 18446744073709551615 kB\nMemAvailable: 1 kB',(0,0))]:
                with self.subTest(text=txt):
                    p.write_text(txt);s=Sample();self.lib.mem(os.fsencode(p),C.byref(s));self.assertEqual((s.ram,s.ram_avail),expected)

    @staticmethod
    def device(base,name,**attrs):
        p=base/name;p.mkdir()
        for k,v in attrs.items(): (p/k).write_text(v+'\n')

    def test_power_no_battery_vs_inaccessible(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);s=Sample();self.lib.power(os.fsencode(p/'absent'),C.byref(s));self.assertEqual((s.power,s.charge),(0,101))
            self.device(p,'ac',type='Mains',online='1');self.device(p,'mouse',type='Battery',scope='Device',capacity='68')
            self.lib.power(os.fsencode(p),C.byref(s));self.assertEqual((s.power,s.charge),(13,101))

    def test_power_one_vs_multiple_and_unreported_percent(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);self.device(p,'bat0',type='Battery',present='1',status='Charging',capacity='0');s=Sample()
            self.lib.power(os.fsencode(p),C.byref(s));self.assertEqual((s.power,s.charge),(51,0))
            (p/'bat0'/'capacity').write_text('255\n');self.lib.power(os.fsencode(p),C.byref(s));self.assertEqual(s.charge,101)
            (p/'bat0'/'capacity').write_text('95\n');self.device(p,'bat1',type='Battery',present='1',status='Discharging',capacity='1')
            self.lib.power(os.fsencode(p),C.byref(s));self.assertEqual((s.power,s.charge),(51,101))

    def test_live_c_abi_and_real_disk(self):
        s=Sample();self.assertEqual(self.lib.blood_sysinfo_snapshot(0,None,0,C.byref(s)),1)
        self.assertEqual(s.threads,os.sysconf('SC_NPROCESSORS_ONLN'));self.assertGreater(s.ram,0);self.assertLessEqual(s.ram_avail,s.ram)
        self.assertGreater(s.ticks,0);self.assertLessEqual(s.idle,s.ticks)
        actual=os.statvfs('.');self.assertEqual(s.disk,actual.f_blocks*actual.f_frsize)
        with tempfile.TemporaryDirectory(prefix='том ') as td:
            b=os.fsencode(td);self.assertEqual(self.lib.blood_sysinfo_snapshot(1,b,len(b),C.byref(s)),1)
            actual=os.statvfs(td);self.assertEqual(s.disk,actual.f_blocks*actual.f_frsize);self.assertEqual(s.threads,0)

    def test_volume_refuses_invalid_or_missing_paths(self):
        with tempfile.TemporaryDirectory() as td:
            b=os.fsencode(Path(td)/'missing');s=Sample()
            for data,n in [(b,len(b)),(b'',0),(b'/\0bad',5),(b'x',32768)]:
                self.assertEqual(self.lib.blood_sysinfo_snapshot(1,data,n,C.byref(s)),0)
                self.assertEqual(s.disk,0)

if __name__=='__main__': unittest.main()
