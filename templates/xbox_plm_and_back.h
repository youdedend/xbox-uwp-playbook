// xbox_plm_and_back.h — Drop-in C++/WinRT Xbox Series X|S Lifecycle, B-Button & 1:1 DPI Guard
// Source: https://github.com/youdedend/xbox-uwp-playbook
//
// Solves three mandatory Xbox Dev Mode UWP behaviors in ~120 lines:
//   1. Landmine #28: SystemNavigationManager::BackRequested -> Handled(true)
//      Without this, pressing B on an Xbox controller immediately closes the app to Dev Home.
//   2. Landmine #41: CoreApplication::Suspending / Resuming (5-second PLM deadline)
//      Acquires SuspendingDeferral, calls IXAudio2::StopEngine() and IDXGIDevice3::Trim()
//      (or user flush/save callback), then restarts audio on Resuming.
//   3. Native 1080p/4K UI: ApplicationViewScaling::TrySetDisableLayoutScaling(true)
//      Disables Xbox's default 150% UWP layout scaling so CoreWindow reports real 1920x1080+.
//
// Usage (call from IFrameworkView::SetWindow / Load AFTER CoreWindow is created):
//
//   xbox::PlmGuard g_plm;
//   xbox::PlmCallbacks cb{};
//   cb.on_suspend = [&]() { SaveSettings(); /* also call dxgiDevice3->Trim() or pass trim_dxgi */ };
//   cb.on_resume  = [&]() { ResumeAudio(); };
//   cb.on_back    = [&]() { /* optional: return true to swallow B */ return true; };
//   g_plm.Install(cb);
//
#pragma once

#include <atomic>
#include <functional>

#if defined(_WIN32) && defined(WINAPI_FAMILY) && (WINAPI_FAMILY == WINAPI_FAMILY_APP)
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <dxgi1_3.h>
#include <wrl/client.h>
#include <winrt/Windows.ApplicationModel.h>
#include <winrt/Windows.ApplicationModel.Core.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.UI.Core.h>
#include <winrt/Windows.UI.ViewManagement.h>
#define XBOX_PLM_HAS_WINRT 1
#else
#define XBOX_PLM_HAS_WINRT 0
#endif

namespace xbox {

struct PlmCallbacks {
    // Called inside Suspending deferral (MUST complete well under 5 seconds!).
    // Flush dirty saves, stop XAudio2 (StopEngine), and trim D3D12/DXGI caches.
    std::function<void()> on_suspend;

    // Called on Resuming from Quick Resume / Guide overlay.
    // Restart XAudio2 (StartEngine) and re-sync timers.
    std::function<void()> on_resume;

    // Optional B-button / BackRequested hook. Return true to mark args.Handled(true)
    // and prevent Xbox from terminating the UWP app to Dev Home. Default: always true.
    std::function<bool()> on_back;
};

#if XBOX_PLM_HAS_WINRT
// Safe helper: calls IDXGIDevice3::Trim() if the supplied IUnknown/ID3D11Device/IDXGIDevice
// supports IDXGIDevice3. (For D3D12, pass an IDXGIDevice3* from DXGI/D3D11on12 or call
// ID3D12CommandQueue GPU idle + flush residency before returning.)
inline bool TryTrimDxgiDevice(IUnknown* device_or_dxgi) noexcept {
    if (!device_or_dxgi) return false;
    Microsoft::WRL::ComPtr<IDXGIDevice3> dxgi3;
    if (SUCCEEDED(device_or_dxgi->QueryInterface(IID_PPV_ARGS(&dxgi3))) && dxgi3) {
        dxgi3->Trim();
        return true;
    }
    return false;
}
#endif

class PlmGuard {
public:
    PlmGuard() = default;
    ~PlmGuard() { Uninstall(); }

    PlmGuard(const PlmGuard&) = delete;
    PlmGuard& operator=(const PlmGuard&) = delete;

    // Call once after CoreWindow is created (e.g., inside IFrameworkView::SetWindow).
    void Install(PlmCallbacks callbacks = {}) {
        callbacks_ = std::move(callbacks);
#if XBOX_PLM_HAS_WINRT
        // 1. Disable Xbox 150% UWP layout scaling (must be called on UI thread).
        try {
            winrt::Windows::UI::ViewManagement::ApplicationViewScaling::TrySetDisableLayoutScaling(true);
        } catch (...) {
        }

        // 2. Swallow SystemNavigationManager::BackRequested so B never exits the app.
        try {
            auto nav = winrt::Windows::UI::Core::SystemNavigationManager::GetForCurrentView();
            back_token_ = nav.BackRequested([this](auto const&, winrt::Windows::UI::Core::BackRequestedEventArgs const& args) {
                bool handle = true;
                if (callbacks_.on_back) {
                    try {
                        handle = callbacks_.on_back();
                    } catch (...) {
                        handle = true;
                    }
                }
                if (handle) {
                    args.Handled(true);
                }
            });
            has_back_token_ = true;
        } catch (...) {
        }

        // 3. Register PLM Suspending (with 5-second deferral) and Resuming.
        try {
            suspend_token_ = winrt::Windows::ApplicationModel::Core::CoreApplication::Suspending(
                [this](auto const&, winrt::Windows::ApplicationModel::SuspendingEventArgs const& args) {
                    auto deferral = args.SuspendingOperation().GetDeferral();
                    suspended_.store(true, std::memory_order_release);
                    try {
                        if (callbacks_.on_suspend) {
                            callbacks_.on_suspend();
                        }
                    } catch (...) {
                    }
                    deferral.Complete();
                });
            has_suspend_token_ = true;

            resume_token_ = winrt::Windows::ApplicationModel::Core::CoreApplication::Resuming(
                [this](auto const&, winrt::Windows::Foundation::IInspectable const&) {
                    suspended_.store(false, std::memory_order_release);
                    try {
                        if (callbacks_.on_resume) {
                            callbacks_.on_resume();
                        }
                    } catch (...) {
                    }
                });
            has_resume_token_ = true;
        } catch (...) {
        }
#endif
    }

    void Uninstall() noexcept {
#if XBOX_PLM_HAS_WINRT
        try {
            if (has_back_token_) {
                winrt::Windows::UI::Core::SystemNavigationManager::GetForCurrentView().BackRequested(back_token_);
                has_back_token_ = false;
            }
            if (has_suspend_token_) {
                winrt::Windows::ApplicationModel::Core::CoreApplication::Suspending(suspend_token_);
                has_suspend_token_ = false;
            }
            if (has_resume_token_) {
                winrt::Windows::ApplicationModel::Core::CoreApplication::Resuming(resume_token_);
                has_resume_token_ = false;
            }
        } catch (...) {
        }
#endif
    }

    bool IsSuspended() const noexcept {
        return suspended_.load(std::memory_order_acquire);
    }

private:
    PlmCallbacks callbacks_{};
    std::atomic<bool> suspended_{false};
#if XBOX_PLM_HAS_WINRT
    winrt::event_token back_token_{};
    winrt::event_token suspend_token_{};
    winrt::event_token resume_token_{};
    bool has_back_token_{false};
    bool has_suspend_token_{false};
    bool has_resume_token_{false};
#endif
};

} // namespace xbox
