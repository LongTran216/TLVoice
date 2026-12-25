"""Bound CPU inference allocations without silently reducing input context.
Settings describe ceilings, not measured RAM or guaranteed fit.
"""
from dataclasses import dataclass, asdict
import os
import re

GIB = 1024**3

@dataclass(frozen=True)
class MemoryProfile:
    name: str
    context: int = 8192
    batch: int = 256
    microbatch: int = 128
    prompt_cache_mib: int = 256
    kv: str = 'f16'

    def flags(self, help_text):
        def has(option):
            return bool(re.search(r'(?<![\w-])'+re.escape(option)+r'(?![\w-])', help_text))
        flags=[]
        for opt,value in (('--batch-size',self.batch),('--ubatch-size',self.microbatch),('--cache-ram',self.prompt_cache_mib)):
            if has(opt): flags.extend([opt,str(value)])
        if has('--no-context-shift'): flags.append('--no-context-shift')
        if self.kv=='q8_0':
            # Quantized V requires a compatible attention implementation.
            # Opt-in only, never silently fall back or claim quality parity.
            if not all(has(opt) for opt in ('--cache-type-k','--cache-type-v','--flash-attn')) or 'q8_0' not in help_text:
                raise ValueError('Runtime không hỗ trợ cấu hình KV Q8 yêu cầu')
            flags.extend(['--cache-type-k','q8_0','--cache-type-v','q8_0','--flash-attn','on'])
        return flags


def select_profile(available, mode=None, kv=None, context=8192):
    mode=(mode or os.environ.get('VNVOICE_AI_MEMORY','auto')).lower()
    kv=(kv or os.environ.get('VNVOICE_AI_KV','f16')).lower()
    if mode not in ('auto','low','balanced','speed') or kv not in ('f16','q8_0') or context not in (4096,8192):
        raise ValueError('Cấu hình bộ nhớ AI không hợp lệ')
    if mode=='auto':
        mode='low' if available is not None and available<7*GIB else 'balanced'
    b,u,c={'low':(128,64,0),'balanced':(256,128,256),'speed':(512,256,512)}[mode]
    return MemoryProfile(mode,context=context,batch=b,microbatch=u,prompt_cache_mib=c,kv=kv)


def admission_bytes(model_bytes, profile):
    # Preserve conservative floor. GGUF size is not actual process RSS.
    return max(5*GIB, model_bytes+2*GIB)


def profile_dict(profile): return asdict(profile)
