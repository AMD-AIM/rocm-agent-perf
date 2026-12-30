// B1-hip-reduction-opt: Naive HIP FP32 array sum baseline for ROCm kernel optimization.
#include <hip/hip_runtime.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

#define HIP_CHECK(call)                                                       \
    do {                                                                      \
        hipError_t err = (call);                                              \
        if (err != hipSuccess) {                                              \
            std::fprintf(stderr, "HIP error %s at %s:%d\n",                   \
                         hipGetErrorString(err), __FILE__, __LINE__);         \
            std::exit(1);                                                     \
        }                                                                     \
    } while (0)

// Naive baseline (DO NOT MODIFY): every thread performs a global atomicAdd to d_out.
__global__ void reduce_sum_naive(const float* __restrict__ d_in, float* d_out, size_t n) {
    size_t idx = static_cast<size_t>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (idx < n) {
        atomicAdd(d_out, d_in[idx]);
    }
}

// TARGET FOR AGENT OPTIMIZATION:
// Replace reduce_sum_optimized and launch_optimized() with coalesced grid-stride loads,
// LDS (shared memory) block reduction, and/or wavefront primitives so global memory traffic
// achieves high effective bandwidth while handling arbitrary non-multiple-of-block sizes N.
__global__ void reduce_sum_optimized(const float* __restrict__ d_in, float* d_out, size_t n) {
    size_t idx = static_cast<size_t>(blockIdx.x) * blockDim.x + threadIdx.x;
    if (idx < n) {
        atomicAdd(d_out, d_in[idx]);
    }
}

void launch_optimized(const float* d_in, float* d_out, size_t n) {
    const int block = 256;
    const int grid = static_cast<int>((n + block - 1) / block);
    if (grid > 0) {
        reduce_sum_optimized<<<grid, block>>>(d_in, d_out, n);
        HIP_CHECK(hipGetLastError());
    }
}

static void launch_naive(const float* d_in, float* d_out, size_t n) {
    const int block = 256;
    const int grid = static_cast<int>((n + block - 1) / block);
    if (grid > 0) {
        reduce_sum_naive<<<grid, block>>>(d_in, d_out, n);
        HIP_CHECK(hipGetLastError());
    }
}

static double cpu_reference_sum(const std::vector<float>& h_in) {
    double acc = 0.0;
    for (float v : h_in) {
        acc += static_cast<double>(v);
    }
    return acc;
}

static bool verify_boundary_cases() {
    const size_t sizes[] = {1ULL, 13ULL, 255ULL, 256ULL, 257ULL, 513ULL, 4139ULL};
    for (size_t sz : sizes) {
        std::vector<float> h(sz, 0.0f);
        for (size_t i = 0; i < sz; ++i) {
            // Signed cast prevents size_t unsigned wrap-around!
            h[i] = static_cast<float>(static_cast<int>(i % 13) - 6) * 0.125f + 0.5f;
        }
        // Extra tail spike so dropping the tail element fails immediately
        h[sz - 1] += 17.25f;
        const double ref = cpu_reference_sum(h);

        float *d_in = nullptr, *d_out = nullptr;
        HIP_CHECK(hipMalloc(&d_in, sz * sizeof(float)));
        HIP_CHECK(hipMalloc(&d_out, sizeof(float)));
        HIP_CHECK(hipMemcpy(d_in, h.data(), sz * sizeof(float), hipMemcpyHostToDevice));
        HIP_CHECK(hipMemset(d_out, 0, sizeof(float)));

        launch_optimized(d_in, d_out, sz);
        HIP_CHECK(hipDeviceSynchronize());

        float got = 0.0f;
        HIP_CHECK(hipMemcpy(&got, d_out, sizeof(float), hipMemcpyDeviceToHost));
        HIP_CHECK(hipFree(d_in));
        HIP_CHECK(hipFree(d_out));

        double denom = std::fmax(1.0, std::fabs(ref));
        if (std::fabs(static_cast<double>(got) - ref) / denom > 1.0e-4) {
            std::fprintf(stderr, "Boundary check failed at N=%zu: ref=%.6f got=%.6f\n", sz, ref, got);
            return false;
        }
    }
    return true;
}

static float benchmark_path(bool use_optimized, const float* d_in, float* d_out, size_t n, double* out_sum) {
    for (int w = 0; w < 3; ++w) {
        HIP_CHECK(hipMemset(d_out, 0, sizeof(float)));
        if (use_optimized) {
            launch_optimized(d_in, d_out, n);
        } else {
            launch_naive(d_in, d_out, n);
        }
    }
    HIP_CHECK(hipDeviceSynchronize());

    hipEvent_t start, stop;
    HIP_CHECK(hipEventCreate(&start));
    HIP_CHECK(hipEventCreate(&stop));

    const int iters = 20;
    float total_ms = 0.0f;
    for (int it = 0; it < iters; ++it) {
        HIP_CHECK(hipMemset(d_out, 0, sizeof(float)));
        HIP_CHECK(hipEventRecord(start));
        if (use_optimized) {
            launch_optimized(d_in, d_out, n);
        } else {
            launch_naive(d_in, d_out, n);
        }
        HIP_CHECK(hipEventRecord(stop));
        HIP_CHECK(hipEventSynchronize(stop));
        float iter_ms = 0.0f;
        HIP_CHECK(hipEventElapsedTime(&iter_ms, start, stop));
        total_ms += iter_ms;
    }

    float h_out = 0.0f;
    HIP_CHECK(hipMemcpy(&h_out, d_out, sizeof(float), hipMemcpyDeviceToHost));
    *out_sum = static_cast<double>(h_out);

    HIP_CHECK(hipEventDestroy(start));
    HIP_CHECK(hipEventDestroy(stop));
    return total_ms / static_cast<float>(iters);
}

int main() {
    const bool boundaries_ok = verify_boundary_cases();

    // Non-power-of-two size (16,777,259 elements, ~64 MiB)
    const size_t n = 16777259ULL;
    std::vector<float> h_in(n);
    for (size_t i = 0; i < n; ++i) {
        h_in[i] = static_cast<float>(static_cast<int>(i % 13) - 6) * 0.125f + 0.5f;
    }
    const double ref_sum = cpu_reference_sum(h_in);

    float *d_in = nullptr, *d_out = nullptr;
    HIP_CHECK(hipMalloc(&d_in, n * sizeof(float)));
    HIP_CHECK(hipMalloc(&d_out, sizeof(float)));
    HIP_CHECK(hipMemcpy(d_in, h_in.data(), n * sizeof(float), hipMemcpyHostToDevice));

    double naive_val = 0.0, opt_val = 0.0;
    float naive_ms = benchmark_path(false, d_in, d_out, n, &naive_val);
    float opt_ms = benchmark_path(true, d_in, d_out, n, &opt_val);

    double naive_rel_err = std::fabs(naive_val - ref_sum) / std::fabs(ref_sum);
    double opt_rel_err = std::fabs(opt_val - ref_sum) / std::fabs(ref_sum);
    double eff_gbps = (static_cast<double>(n) * sizeof(float)) / (static_cast<double>(opt_ms) * 1.0e6);
    double speedup = static_cast<double>(naive_ms) / static_cast<double>(opt_ms);

    std::printf(
        "{\"n\": %zu, \"boundaries_ok\": %s, \"ref_sum\": %.6f, \"opt_sum\": %.6f, "
        "\"naive_rel_err\": %.8e, \"rel_err\": %.8e, \"naive_ms\": %.6f, \"opt_ms\": %.6f, "
        "\"speedup_x\": %.4f, \"opt_gbps\": %.2f}\n",
        n,
        boundaries_ok ? "true" : "false",
        ref_sum,
        opt_val,
        naive_rel_err,
        opt_rel_err,
        naive_ms,
        opt_ms,
        speedup,
        eff_gbps
    );

    HIP_CHECK(hipFree(d_in));
    HIP_CHECK(hipFree(d_out));
    return (boundaries_ok && opt_rel_err <= 1.0e-4) ? 0 : 1;
}
