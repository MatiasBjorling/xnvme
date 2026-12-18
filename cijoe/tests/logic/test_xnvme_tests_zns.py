import re

import pytest

from ..conftest import get_osname, xnvme_cli_args, xnvme_parametrize


def test_enum(cijoe):
    err, _ = cijoe.run("xnvme test zns enum")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin"])
def test_info(cijoe, device, be_opts, cli_args):
    err, _ = cijoe.run(f"xnvme test zns info {cli_args}")
    assert not err


@xnvme_parametrize(labels=["zns", "changes_log"], opts=["be", "admin"])
def test_changes(cijoe, device, be_opts, cli_args):
    err, state = cijoe.run(f"xnvme test zns changes {cli_args}")
    if be_opts["admin"] == "block":
        # Linux block admin cannot issue Get Log Page (ENOSYS).
        assert err and "'xnvme_znd_log_changes_from_dev()': {errno: -38," in state.output()
    else:
        assert not err, state.output()
        assert "nidents:" in state.output()
        assert "expect failure" not in state.output()


@xnvme_parametrize(labels=["zns"], opts=["be", "admin"])
def test_idfy_ctrlr(cijoe, device, be_opts, cli_args):
    err, _ = cijoe.run(f"xnvme test zns idfy-ctrlr {cli_args}")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin"])
def test_idfy_ns(cijoe, device, be_opts, cli_args):
    err, _ = cijoe.run(f"xnvme test zns idfy-ns {cli_args}")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_append(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] in ["psync", "block"]:
        pytest.skip(reason="ENOSYS: sync=[psync,block] cannot do mgmt send/receive")

    admin_opts = {k: be_opts[k] for k in ["be", "admin"]}
    admin_args = xnvme_cli_args(device, admin_opts)

    nlb = "1"
    slba = "0x0"

    err, _ = cijoe.run(f"xnvme test zns mgmt-reset {admin_args} --slba {slba}")
    assert not err

    for index in range(3):
        err, state = cijoe.run(
            f"xnvme test zns append {cli_args} --slba {slba} --nlb {nlb}"
        )
        assert not err
        assert f"Appended to slba: 0x{index * (int(nlb) + 1):016x}" in state.output()


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_report_all(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] == "psync":
        pytest.skip(reason="ENOSYS: psync(pwrite/pread) cannot do mgmt send/receive")

    err, state = cijoe.run(f"xnvme test zns report {cli_args}")
    assert not err, state.output()
    starts = re.findall(r"- \{zslba: (0x[0-9a-fA-F]+),", state.output())
    assert starts
    last = starts[-1]
    for limit in (0, min(2, len(starts))):
        err, state = cijoe.run(
            f"xnvme test zns report {cli_args} --slba {last} --limit {limit}"
        )
        assert not err, state.output()
        assert re.findall(r"- \{zslba: (0x[0-9a-fA-F]+),", state.output()) == [last]


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_report_limit(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] == "psync":
        pytest.skip(reason="ENOSYS: psync(pwrite/pread) cannot do mgmt send/receive")

    err, _ = cijoe.run(f"xnvme test zns report {cli_args} --slba 0x0 --limit 1")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_report_single(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] == "psync":
        pytest.skip(reason="ENOSYS: psync(pwrite/pread) cannot do mgmt send/receive")

    err, _ = cijoe.run(f"xnvme test zns report {cli_args} --slba 0x26400 --limit 1")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_report_some(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] == "psync":
        pytest.skip(reason="ENOSYS: psync(pwrite/pread) cannot do mgmt send/receive")

    err, _ = cijoe.run(f"xnvme test zns report {cli_args} --slba 0x1dc00 --limit 10")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_read(cijoe, device, be_opts, cli_args):
    if be_opts["sync"] in ["psync", "block"]:
        pytest.skip(reason="ENOSYS: sync=[psync,block] cannot do mgmt send/receive")

    err, _ = cijoe.run(f"xnvme test zns read {cli_args} --slba 0x0 --nlb 0")
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_reset_report_write_report(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] in ["psync", "block"]:
        pytest.skip(reason="ENOSYS: sync=[psync,block] cannot do mgmt send/receive")

    slba = "0x0"
    nlb = "0"
    limit = "0"

    err, _ = cijoe.run(f"xnvme test zns mgmt-reset {cli_args} --slba {slba}")
    assert not err

    err, _ = cijoe.run(
        f"xnvme test zns report {cli_args} --slba {slba} --limit {limit}"
    )
    assert not err

    err, _ = cijoe.run(f"xnvme test zns write {cli_args} --slba {slba} --nlb {nlb}")
    assert not err

    err, _ = cijoe.run(
        f"xnvme test zns report {cli_args} --slba {slba} --limit {limit}"
    )
    assert not err


@xnvme_parametrize(labels=["zns"], opts=["be", "admin", "sync"])
def test_reset_open_report(cijoe, device, be_opts, cli_args):
    if get_osname() == "freebsd" and be_opts["be"] not in [
        "spdk",
        "ramdisk_emu",
        "ramdisk_thrpool",
    ]:
        pytest.skip(reason="Freebsd kernel doesn't support zns")
    if be_opts["sync"] in ["psync", "block"]:
        pytest.skip(reason="ENOSYS: sync=[psync,block] cannot do mgmt send/receive")

    slba = "0x0"
    limit = "1"

    err, _ = cijoe.run(f"xnvme test zns mgmt-reset {cli_args} --slba {slba}")
    assert not err

    err, _ = cijoe.run(f"xnvme test zns mgmt-open {cli_args} --slba {slba}")
    assert not err

    err, _ = cijoe.run(
        f"xnvme test zns report {cli_args} --slba {slba} --limit {limit}"
    )
    assert not err
