from nmigen.build import *


__all__ = ["SPIResource"]


def SPIResource(name, number, *, cs, clk, mosi, miso, dir="o", int=None, reset=None, attrs=None):
    io = []
    
    if dir not in ["o", "i"]:
        raise ValueError("Argument dir must contain \"o\" or \"i\", not {}.".format(dir))

    io.append(Subsignal("cs", PinsN(cs, dir=dir)))
    io.append(Subsignal("clk", Pins(clk, dir=dir)))
    io.append(Subsignal("mosi", Pins(mosi, dir=dir)))
    io.append(Subsignal("miso", Pins(miso, dir="i" if dir == "o" else "i")))
    if dir == "o" and int is not None:  # Only makes sense for primary to be interrupted.
        io.append(Subsignal("int", Pins(int, dir="i")))
    if reset is not None:
        io.append(Subsignal("reset", Pins(reset, dir=dir)))
    if attrs is not None:
        io.append(attrs)
    return Resource(name, number, *io)
