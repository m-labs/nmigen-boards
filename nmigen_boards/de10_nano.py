import os
import subprocess

from nmigen.build import *
from nmigen.vendor.altera import *
from .dev import *


__all__ = ["DE10NanoPlatform"]


class DE10NanoPlatform(AlteraPlatform):
    device      = "5CSEBA6" # Cyclone V SE 110K LEs
    package     = "U23" # UBGA-672
    speed       = "I7"
    default_clk = "clk50"
    resources   = [
        Resource("clk50", 0, Pins("V11", dir="i"),
                 Clock(50e6), Attrs(io_standard="3.3-V LVTTL")),
        Resource("clk50", 1, Pins("Y13", dir="i"),
                 Clock(50e6), Attrs(io_standard="3.3-V LVTTL")),

        Resource("user_led", 0, Pins("W15",  dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 1, Pins("AA24", dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 2, Pins("V16",  dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 3, Pins("V15",  dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 4, Pins("AF26", dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 5, Pins("AE26", dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 6, Pins("Y16",  dir="o"), Attrs(io_standard="3.3-V LVTTL")),
        Resource("user_led", 7, Pins("AA23", dir="o"), Attrs(io_standard="3.3-V LVTTL")),
    ]
    connectors  = [
    ]

    # TODO: figure out how to program via Blaster II


if __name__ == "__main__":
    from ._blinky import Blinky
    DE10NanoPlatform().build(Blinky(), do_program=False)
