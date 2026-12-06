// xbox_wifi_log_server.h — Zero-PC Phone-to-Xbox Local Wi-Fi Log Server (WinSock2, UWP-legal)
// Requires <Capability Name="privateNetworkClientServer" /> and ws2_32.lib.
// Usage:
//   xbox::net::WifiLogServer srv;
//   srv.Start(localStateDir, 8080); // Phone browser opens http://<xbox-ip>:8080
// Source: https://github.com/youdedend/xbox-uwp-playbook
#pragma once

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <string>
#include <thread>
#include <vector>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <fileapifromapp.h>
#pragma comment(lib, "ws2_32.lib")

namespace xbox::net {

class WifiLogServer {
public:
    ~WifiLogServer() { Stop(); }

    bool Start(const std::wstring& localStateDir, uint16_t port = 8080) {
        if (m_running.exchange(true)) return true;
        m_dir = localStateDir;
        if (!m_dir.empty() && m_dir.back() != L'\\' && m_dir.back() != L'/') m_dir += L'\\';
        m_port = port;

        WSADATA wsa{};
        if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0) {
            m_running = false;
            return false;
        }
        m_listen = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        if (m_listen == INVALID_SOCKET) {
            WSACleanup();
            m_running = false;
            return false;
        }
        int opt = 1;
        setsockopt(m_listen, SOL_SOCKET, SO_REUSEADDR, reinterpret_cast<const char*>(&opt), sizeof(opt));

        sockaddr_in addr{};
        addr.sin_family = AF_INET;
        addr.sin_addr.s_addr = htonl(INADDR_ANY);
        addr.sin_port = htons(port);
        if (bind(m_listen, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) != 0 ||
            listen(m_listen, 4) != 0) {
            closesocket(m_listen);
            m_listen = INVALID_SOCKET;
            WSACleanup();
            m_running = false;
            return false;
        }
        m_thread = std::thread([this]() { ServeLoop(); });
        return true;
    }

    void Stop() {
        if (!m_running.exchange(false)) return;
        if (m_listen != INVALID_SOCKET) {
            closesocket(m_listen);
            m_listen = INVALID_SOCKET;
        }
        if (m_thread.joinable()) m_thread.join();
        WSACleanup();
    }

private:
    static bool IsSafeFilename(const std::string& name) {
        if (name.empty() || name.size() > 128) return false;
        if (name.find("..") != std::string::npos) return false;
        for (char c : name) {
            if (c == '/' || c == '\\' || c == ':' || static_cast<unsigned char>(c) < 32) return false;
        }
        return true;
    }

    static void SendAll(SOCKET s, const char* data, size_t len) {
        size_t sent = 0;
        while (sent < len) {
            int n = send(s, data + sent, static_cast<int>(len - sent), 0);
            if (n <= 0) break;
            sent += static_cast<size_t>(n);
        }
    }

    void HandleClient(SOCKET client) {
        char req[1024]{};
        int n = recv(client, req, sizeof(req) - 1, 0);
        if (n <= 0) { closesocket(client); return; }
        std::string line(req, static_cast<size_t>(n));
        if (line.rfind("GET /file/", 0) == 0) {
            size_t end = line.find(' ', 10);
            std::string fname = (end != std::string::npos) ? line.substr(10, end - 10) : "";
            if (IsSafeFilename(fname)) {
                std::wstring wname(fname.begin(), fname.end());
                std::wstring full = m_dir + wname;
                HANDLE h = CreateFile2FromAppW(full.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, OPEN_EXISTING, nullptr);
                if (h != INVALID_HANDLE_VALUE) {
                    LARGE_INTEGER sz{};
                    GetFileSizeEx(h, &sz);
                    std::string hdr = "HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
                                      "Content-Disposition: attachment; filename=\"" + fname + "\"\r\n"
                                      "Content-Length: " + std::to_string(sz.QuadPart) + "\r\nConnection: close\r\n\r\n";
                    SendAll(client, hdr.data(), hdr.size());
                    char buf[8192];
                    DWORD rd = 0;
                    while (ReadFile(h, buf, sizeof(buf), &rd, nullptr) && rd > 0) {
                        SendAll(client, buf, rd);
                    }
                    CloseHandle(h);
                    closesocket(client);
                    return;
                }
            }
            const char* nf = "HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\nNot found";
            SendAll(client, nf, std::strlen(nf));
            closesocket(client);
            return;
        }

        // Index page listing LocalState *.log / *.txt files
        std::string body = "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
                           "<title>Xbox Dev Logs</title><style>body{font-family:sans-serif;background:#111;color:#eee;padding:20px}"
                           "a{display:block;padding:12px;margin:8px 0;background:#1e2430;color:#7dd3fc;text-decoration:none;border-radius:8px}</style></head>"
                           "<body><h2>Xbox LocalState Logs</h2>";
        WIN32_FIND_DATAW fd{};
        HANDLE hf = FindFirstFileExFromAppW((m_dir + L"*").c_str(), FindExInfoBasic, &fd, FindExSearchNameMatch, nullptr, 0);
        if (hf != INVALID_HANDLE_VALUE) {
            do {
                if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {
                    std::wstring wn(fd.cFileName);
                    std::string fn(wn.begin(), wn.end());
                    if (fn.find(".log") != std::string::npos || fn.find(".txt") != std::string::npos) {
                        body += "<a href='/file/" + fn + "'>" + fn + "</a>";
                    }
                }
            } while (FindNextFileW(hf, &fd));
            FindClose(hf);
        }
        body += "</body></html>";
        std::string hdr = "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: " +
                          std::to_string(body.size()) + "\r\nConnection: close\r\n\r\n";
        SendAll(client, hdr.data(), hdr.size());
        SendAll(client, body.data(), body.size());
        closesocket(client);
    }

    void ServeLoop() {
        while (m_running.load()) {
            SOCKET c = accept(m_listen, nullptr, nullptr);
            if (c == INVALID_SOCKET) break;
            HandleClient(c);
        }
    }

    std::wstring      m_dir;
    uint16_t          m_port = 8080;
    SOCKET            m_listen = INVALID_SOCKET;
    std::atomic<bool> m_running{false};
    std::thread       m_thread;
};

} // namespace xbox::net
#endif
