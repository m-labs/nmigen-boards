from nmigen.build import *


__all__ = ["SPIResource"]


def SPIResource(number, *, cs, clk, mosi, miso, int=None, reset=None, attrs=None, name="spi", role="host"):
    def get_dir(host_out=True):
        if host_out:
            return "o" if role == "host" else "i"
        else:
            return "i" if role == "host" else "o"
        
    if role not in ["host", "device"]:
        raise ValueError("Argument \"role\" must be \"host\" or \"device\", not {}.".format(role))
    
    io = []
    io.append(Subsignal("cs", PinsN(cs, dir=get_dir())))
    io.append(Subsignal("clk", Pins(clk, dir=get_dir())))
    io.append(Subsignal("mosi", Pins(mosi, dir=get_dir())))
    io.append(Subsignal("miso", Pins(miso, dir=get_dir(False))))
    if role == "host" and int is not None:  # Only makes sense for host to be interrupted.
        io.append(Subsignal("int", Pins(int, dir="i")))
    if reset is not None:
        io.append(Subsignal("reset", Pins(reset, dir=get_dir())))
    if attrs is not None:
        io.append(attrs)
    return Resource(name, number, *io)
