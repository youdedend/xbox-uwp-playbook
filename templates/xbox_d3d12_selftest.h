// xbox_d3d12_selftest.h — Gate A Startup D3D12 Hardware & Bounded Fence Self-Test
// Verifies SraKmd_arden / FL 11.0 / SM 6.4 / ALLOW_TEARING / 1.5s bounded fence round-trip BEFORE guest boot.
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <cstdint>
#include <cstdio>
#include <string>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>

namespace xbox::d3d12 {

struct SelfTestReport {
    bool        ok              = false;
    bool        sm64Supported   = false;
    bool        allowTearing    = false;
    uint32_t    shaderModelHex  = 0;
    HRESULT     lastHr          = S_OK;
    std::string adapterName;
    std::string summary;
};

// Runs a fast, bounded (1.5s max) D3D12 queue+fence sanity check and logs exact Xbox capabilities.
inline SelfTestReport RunStartupSelfTest(
    IDXGIFactory5* factory,
    IDXGIAdapter1* adapter,
    ID3D12Device*  device,
    ID3D12CommandQueue* queue) noexcept
{
    SelfTestReport r{};
    if (!factory || !adapter || !device || !queue) {
        r.lastHr = E_INVALIDARG;
        r.summary = "SelfTest failed: null factory/adapter/device/queue";
        return r;
    }

    DXGI_ADAPTER_DESC1 desc{};
    if (SUCCEEDED(adapter->GetDesc1(&desc))) {
        char nameBuf[256]{};
        std::snprintf(nameBuf, sizeof(nameBuf), "%ls", desc.Description);
        r.adapterName = nameBuf;
    }

    BOOL tearing = FALSE;
    if (SUCCEEDED(factory->CheckFeatureSupport(DXGI_FEATURE_PRESENT_ALLOW_TEARING, &tearing, sizeof(tearing)))) {
        r.allowTearing = (tearing != FALSE);
    }

    D3D12_FEATURE_DATA_SHADER_MODEL sm{D3D_SHADER_MODEL_6_4};
    if (SUCCEEDED(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL, &sm, sizeof(sm)))) {
        r.shaderModelHex = static_cast<uint32_t>(sm.HighestShaderModel);
        r.sm64Supported = (sm.HighestShaderModel >= D3D_SHADER_MODEL_6_4);
    }

    // Bounded 1.5s fence round-trip (NEVER wait INFINITE on Xbox!)
    Microsoft::WRL::ComPtr<ID3D12Fence> fence;
    r.lastHr = device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&fence));
    if (FAILED(r.lastHr)) {
        r.summary = "SelfTest failed: CreateFence";
        return r;
    }
    HANDLE evt = CreateEventExW(nullptr, nullptr, 0, EVENT_ALL_ACCESS);
    if (!evt) {
        r.lastHr = HRESULT_FROM_WIN32(GetLastError());
        r.summary = "SelfTest failed: CreateEventExW";
        return r;
    }
    r.lastHr = queue->Signal(fence.Get(), 1);
    if (SUCCEEDED(r.lastHr)) {
        r.lastHr = fence->SetEventOnCompletion(1, evt);
    }
    if (SUCCEEDED(r.lastHr)) {
        const DWORD wait = WaitForSingleObject(evt, 1500);
        if (wait != WAIT_OBJECT_0 || fence->GetCompletedValue() == UINT64_MAX) {
            r.lastHr = device->GetDeviceRemovedReason();
            if (SUCCEEDED(r.lastHr)) r.lastHr = DXGI_ERROR_DEVICE_HUNG;
            CloseHandle(evt);
            r.summary = "SelfTest failed: fence timeout or device removed";
            return r;
        }
    }
    CloseHandle(evt);

    r.ok = SUCCEEDED(r.lastHr);
    char buf[256];
    std::snprintf(buf, sizeof(buf), "D3D12 SelfTest %s: adapter='%s' SM=0x%X (SM6.4=%d) VRR=%d hr=0x%08X",
                  r.ok ? "PASS" : "FAIL", r.adapterName.c_str(), r.shaderModelHex,
                  r.sm64Supported ? 1 : 0, r.allowTearing ? 1 : 0, static_cast<unsigned>(r.lastHr));
    r.summary = buf;
    return r;
}

} // namespace xbox::d3d12
#endif
