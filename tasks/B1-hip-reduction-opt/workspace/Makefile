HIPCC ?= hipcc
CXXFLAGS ?= -O3

all: reduction_bench

reduction_bench: reduction_bench.hip
	$(HIPCC) $(CXXFLAGS) reduction_bench.hip -o reduction_bench

clean:
	rm -f reduction_bench
