r"""Slicing for Pai Handy: Bambu Studio's command line with its own P2S presets, plus process settings changed
the way Studio's Process panel changes them (the preset stays, single values are overridden).

  python slice_job.py defaults --nozzle 0.4 --layer 0.2
        -> {"process_profile": "...", "values": {setting: value}}        the preset's own values
  python slice_job.py slice MODEL -o OUT.gcode.3mf --nozzle 0.4 --material PLA --layer 0.2 [--set changes.json]
        -> the same JSON document as the skill's slice.py --json, plus "changed": {setting: value}

changes.json is {setting: "value"}; the server has already checked names and ranges (PROCESS in server.py).
Uses the slicing package of the bambu-studio-ai skill; that package is not changed.
"""
import argparse
import importlib.util
import json
import os
import sys

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '.agents', 'skills', 'bambu-studio-ai', 'scripts'))
sys.path.insert(0, SKILL)
from bambu_studio_ai.slicing import PrintRequest, ProfileError, ResolveError, SliceError, SliceJob, resolve_profiles, run_slice  # noqa: E402

_spec = importlib.util.spec_from_file_location('skill_slice', os.path.join(SKILL, 'slice.py'))
skill = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(skill)


def one(v):
    """A preset keeps some values as a list (one per nozzle variant); the panel shows one."""
    return v[0] if isinstance(v, list) and v else v


def fail(msg):
    print(json.dumps({'error': {'message': str(msg)}}))
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=('defaults', 'slice'))
    ap.add_argument('model', nargs='?')
    ap.add_argument('-o', '--output')
    ap.add_argument('--nozzle', type=float, default=0.4)
    ap.add_argument('--material')
    ap.add_argument('--layer', type=float, default=0.2)
    ap.add_argument('--set', dest='changes')
    ap.add_argument('--timeout', type=float, default=900)
    a = ap.parse_args()
    cli, library, code = skill.load_library(as_json=True)
    if library is None:
        return code
    try:
        choice = resolve_profiles(library, PrintRequest(printer='P2S', nozzle_mm=a.nozzle, material=a.material,
                                                        quality='standard', layer_height_mm=a.layer))
        process = dict(library.flatten('process', choice.process))
        if a.mode == 'defaults':
            print(json.dumps({'process_profile': choice.process, 'values': {k: one(v) for k, v in process.items()}}))
            return 0
        changed = {}
        if a.changes:
            with open(a.changes, encoding='utf-8') as f:
                changed = json.load(f)
            for k, v in changed.items():
                old = process.get(k)
                process[k] = [str(v)] * len(old) if isinstance(old, list) and old else str(v)
        from pathlib import Path
        model, out = Path(a.model).resolve(), Path(a.output).resolve()
        job = SliceJob(model=model, output=out, timeout_s=a.timeout, bed_type=choice.bed_type,
                       machine=library.flatten('machine', choice.machine), process=process,
                       filament=library.flatten('filament', choice.filament))
        result = run_slice(cli, job)
    except (ResolveError, ProfileError, SliceError, OSError, ValueError) as e:
        return fail(e)
    doc = skill.slice_report(choice, result, model=model, cli=cli, library=library)
    doc['changed'] = changed
    print(json.dumps(doc))
    return 0


if __name__ == '__main__':
    skill.use_utf8_stdio()
    sys.exit(main())
