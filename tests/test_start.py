from __future__ import annotations

import json
from pathlib import Path
import pytest
import start


def _setup_files(tmp_path, monkeypatch, pid=44444, meta=True):
    pf = tmp_path / "healing.pid"
    mf = tmp_path / "healing.pid.json"
    vf = tmp_path / "vite.pid"
    vm = tmp_path / "vite.pid.json"
    pf.write_text(str(pid))
    if meta:
        mf.write_text(json.dumps({"pid": pid, "started_at": 1}))
    for name, val in {"PID_FILE": pf, "PID_META": mf, "VITE_PID_FILE": vf, "VITE_META": vm}.items():
        monkeypatch.setattr(start, name, val)
    return pf, mf


def test_stop_refuses_unverified_pid_and_keeps_file(tmp_path, monkeypatch):
    pf, mf = _setup_files(tmp_path, monkeypatch, meta=False)
    monkeypatch.setattr(start, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(start, "_pid_identity_ok", lambda pid, meta: False)
    called = []
    monkeypatch.setattr(start, "_kill_pid", lambda pid, timeout=8: called.append(pid) or True)
    assert start.stop_process() is False
    assert pf.exists() and called == []


def test_stop_keeps_pid_when_kill_fails(tmp_path, monkeypatch):
    pf, mf = _setup_files(tmp_path, monkeypatch, meta=True)
    monkeypatch.setattr(start, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(start, "_pid_identity_ok", lambda pid, meta: True)
    monkeypatch.setattr(start, "_kill_pid", lambda pid, timeout=8: False)
    assert start.stop_process() is False
    assert pf.exists() and mf.exists()


def test_stop_cleans_pid_only_after_confirmed_exit(tmp_path, monkeypatch):
    pf, mf = _setup_files(tmp_path, monkeypatch, meta=True)
    alive = {"v": True}
    monkeypatch.setattr(start, "_pid_alive", lambda pid: alive["v"])
    monkeypatch.setattr(start, "_pid_identity_ok", lambda pid, meta: True)
    def kill(pid, timeout=8):
        alive["v"] = False
        return True
    monkeypatch.setattr(start, "_kill_pid", kill)
    assert start.stop_process() is True
    assert not pf.exists() and not mf.exists()


def test_stop_is_idempotent_when_no_pid(tmp_path, monkeypatch):
    _setup_files(tmp_path, monkeypatch)
    monkeypatch.setattr(start, "PID_FILE", tmp_path / "missing.pid")
    monkeypatch.setattr(start, "PID_META", tmp_path / "missing.json")
    assert start.stop_process() is True
