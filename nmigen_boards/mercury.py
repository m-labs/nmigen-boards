import os
import subprocess

from nmigen.build import *
from nmigen.vendor.xilinx_spartan_3_6 import *
from .dev import *


__all__ = ["MercuryPlatform"]


class MercuryPlatform(XilinxSpartan3APlatform):
    """
    Original Mercury Board from Micro-Nova: https://www.micro-nova.com

    Mercury Manual: https://www.micro-nova.com/s/mercury_rm.pdf
    Mercury Schematic: https://www.micro-nova.com/s/mercury_schematic.pdf

    The Mercury board is often paired with an extension board called the
    Baseboard, which provides an ample set of I/O for FPGA beginners.

    Baseboard Manual: https://www.micro-nova.com/s/baseboard_rm.pdf
    Baseboard Schematics: https://www.micro-nova.com/s/baseboard_schematic.pdf

    Mercury and Baseboard Resources: https://www.micro-nova.com/resources-mercury
    """

    device  = "xc3s200a"
    package = "vq100"
    speed   = "4"

    resources = [
        Resource("clk50", 0, Pins("P43", dir="i"),
                 Attrs(IOSTANDARD="LVCMOS33"), Clock(50e6)),

        Resource("user_btn", 0, Pins("P41", dir="i"),
                 Attrs(IOSTANDARD="LVTTL")),

        # The serial interface and flash memory have a shared SPI bus.
        # FPGA is secondary.
        Resource("spiserial", 0,
            Subsignal("cs", PinsN("P39", dir="i")),
            Subsignal("clk", Pins("P53", dir="i")),
            Subsignal("mosi", Pins("P46", dir="i")),
            Subsignal("miso", Pins("P51", dir="o")),
            Attrs(IOSTANDARD="LVTTL")
        ),

        # FPGA is primary.
        *SPIFlashResources(0,
            cs="P27", clk="P53", mosi="P46", miso="P51",
            attrs=Attrs(IO_STANDARD="LVTTL")
        ),

        # ADC over SPI- FPGA is primary.
        Resource("adc", 0,
            Subsignal("cs", PinsN("P12", dir="o")),
            Subsignal("clk", Pins("P9", dir="o")),
            Subsignal("mosi", Pins("P10", dir="o")),
            Subsignal("miso", Pins("P21", dir="i")),
            Attrs(IOSTANDARD="LVTTL")
        ),

        # GPIO control- SRAM and connectors are shared: these pins control how
        # to access each. Recommended to combine with gpio_sram_bus extension,
        # since these pins are related but not exposed on connectors.
        Resource("gpio_ctl", 0,
            Subsignal("ce", PinsN("P3", dir="o")),  # Memory chip-enable.
            # Called MEM_CEN in schematic.
            Subsignal("bussw_oe", Pins("P30N", dir="o")),  # 5V tolerant GPIO
            # is shared w/ memory using this pin.
            Attrs(IOSTANDARD="LVTTL", SLEW="FAST")
        )
    ]

    # Perhaps define some connectors as having a specific purpose- i.e. a 5V GPIO
    # bus with data, peripheral-select, and control signals?
    connectors = [
        Connector("gpio", 0, """P59 P60 P61 P62 P64 P57
                        P56 P52 P50 P49 P85 P84
                        P83 P78 P77 P65 P70 P71
                        P72 P73 P5 P4 P6 P98
                        P94 P93 P90 P89 P88 P86"""),  # 5V I/O- LVTTL.
        Connector("dio", 0, "P20 P32 P33 P34 P35 P36 P37"),  # Fast 3.3V IO
        # (Directly attached to FPGA)- LVCMOS33.
        Connector("clkio", 0, "P40 P44"),  # Clock IO (Can be used as GPIO)-
        # LVCMOS33.
        Connector("input", 0, "P68 P97 P7 P82"),  # Input-only pins- LVCMOS33.
        Connector("led", 0, "P13 P15 P16 P19"),  # LEDs can be used as pins
        # as well- LVTTL.
        Connector("pmod", 0, "P5 P4 P6 P98 P94 P93 P90 P89")  # Baseboard PMOD.
        # Overlaps w/ GPIO bus.
    ]

    # Some default useful extensions. Attach to platform using:
    # p.add_resources(p.leds)
    # pmod_btn = plat.request("user_led")
    leds = [
        Resource("user_led", 0, Pins("1", dir="o", conn=("led", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_led", 1, Pins("2", dir="o", conn=("led", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_led", 2, Pins("3", dir="o", conn=("led", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_led", 3, Pins("4", dir="o", conn=("led", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
    ]

    # SRAM and 5V-tolerant I/O share a parallel bus on 200k gate version.
    # The SRAM controller needs to take care of switching the bus between
    # the two. Meant to be Cat() into one GPIO bus, and combined with gpio_ctl.
    gpio_sram = [
        Resource("gpio_sram_bus", 0,
            Subsignal("a", Pins(""" 1  2  3  4  5  6  7  8  9 10
                                   11 12 13 14 15 16 17 18 19 20""", dir="o",
                                conn=("gpio", 0))),
            # A19 is actually unused- free for GPIO
            # 8-bit data bus
            Subsignal("d", Pins("21 22 23 24 25 26 27 28", dir="io",
                                conn=("gpio", 0))),
            Subsignal("we", PinsN("29", dir="o", conn=("gpio", 0))),
            # "Unused" is only used by GPIO, but is included here for
            # consistency.
            Subsignal("unused", Pins("30", dir="io", conn=("gpio", 0))),
            # Subsignal("oe_n", Pins()),  # If OE wasn't tied to ground on
            # Mercury, this pin would be here.
            Attrs(IOSTANDARD="LVTTL", SLEW="FAST")
        )
    ]

    # The "serial port" is in fact over SPI. The creators of the board provide
    # a VHDL file for talking over this interface. In light of space
    # constraints and the fact that both the FT245RL and FPGA can BOTH be
    # SPI primaries, however, it may be necessary to sacrifice two "high-speed"
    # (DIO, INPUT) pins instead.
    serial = [
        Resource("uart", 0,
            Subsignal("tx", Pins("1", dir="o", conn=("dio", 0))),  # FTDI D1
            Subsignal("rx", Pins("1", dir="i", conn=("input", 1))), # FTDI D0
            Attrs(IOSTANDARD="LVCMOS33")
        )
    ]

    # The remaining peripherals only make sense w/ the Baseboard installed.
    # See: http://www.micro-nova.com/mercury-baseboard/
    user_sw = [
        Resource("user_sw", 0, Pins("1", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 1, Pins("2", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 2, Pins("3", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 3, Pins("4", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 4, Pins("5", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 5, Pins("6", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 6, Pins("7", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_sw", 7, Pins("8", dir="i", conn=("gpio", 0)),
                 Attrs(IOSTANDARD="LVTTL"))
    ]

    user_btn = [
        Resource("user_btn", 1, Pins("1", dir="i", conn=("input", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_btn", 2, Pins("2", dir="i", conn=("input", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_btn", 3, Pins("3", dir="i", conn=("input", 0)),
                 Attrs(IOSTANDARD="LVTTL")),
        Resource("user_btn", 4, Pins("4", dir="i", conn=("input", 0)),
                 Attrs(IOSTANDARD="LVTTL"))
    ]

    vga = [
        Resource("vga_out", 0,
            Subsignal("hsync", PinsN("led_0:3", dir="o")),
            Subsignal("vsync", PinsN("led_0:4", dir="o")),

            Subsignal("r", Pins("dio_0:1 dio_0:2 dio_0:3", dir="o")),
            Subsignal("g", Pins("dio_0:4 dio_0:5 dio_0:6", dir="o")),
            Subsignal("b", Pins("dio_0:7 clkio_0:1", dir="o")),
            Attrs(IOSTANDARD="LVCMOS33", SLEW="FAST")
        )
    ]

    extclk = [
        Resource("extclk", 0, Pins("1", dir="i", conn=("clkio", 1)),
                 Attrs(IOSTANDARD="LVCMOS33"))
    ]

    sevenseg = [
        Resource("sevenseg", 0,
             Subsignal("a", PinsN("13", dir="o", conn=("gpio", 0))),
             Subsignal("b", PinsN("14", dir="o", conn=("gpio", 0))),
             Subsignal("c", PinsN("15", dir="o", conn=("gpio", 0))),
             Subsignal("d", PinsN("16", dir="o", conn=("gpio", 0))),
             Subsignal("e", PinsN("17", dir="o", conn=("gpio", 0))),
             Subsignal("f", PinsN("18", dir="o", conn=("gpio", 0))),
             Subsignal("g", PinsN("19", dir="o", conn=("gpio", 0))),
             Subsignal("dp", PinsN("20", dir="o", conn=("gpio", 0))),
             Subsignal("en", Pins("9 10 11 12", dir="o",
                                  conn=("gpio", 0))),
             Attrs(IOSTANDARD="LVTTL")
        )
    ]

    ps2 = [
        Resource("ps2", 0,
             Subsignal("clk", Pins("2", dir="io", conn=("led", 0))),
             Subsignal("data", Pins("1", dir="io", conn=("led", 0))),
             Attrs(IOSTANDARD="LVTTL")
        )
    ]

    audio = [
        Resource("audio", 0,
             Subsignal("l", Pins("30", dir="o", conn=("gpio", 0))),
             Subsignal("r", Pins("29", dir="o", conn=("gpio", 0))),
             Attrs(IOSTANDARD="LVTTL")
        )
    ]

    def toolchain_program(self, products, name):
        # https://github.com/cr1901/mercpcl
        mercpcl = os.environ.get("MERCPCL", "mercpcl")
        with products.extract("{}.bin".format(name)) as bitstream_filename:
            subprocess.check_call([mercpcl, bitstream_filename])

    # Convenience method to connect all baseboard I/O at once.
    def connect_baseboard(self):
        self.add_resources(self.user_sw + self.user_btn + self.vga +
                           self.extclk + self.sevenseg + self.ps2 + self.audio)

if __name__ == "__main__":
    from ._blinky import Blinky
    p = MercuryPlatform()
    p.add_resources(p.leds)
    p.build(Blinky("clk50"), do_program=True)
