/*
    This source file is part of Rig It, a game built on Rigs of Rods.
    Licensed under the GNU General Public License version 3, like the rest.
*/

/// @file
/// Rig It: how a friend's game gets to this PC. The router is asked to let it in (UPnP, then NAT-PMP). If it won't, this finds out every address
/// a friend could still use: the one the internet sees, those of VPNs like Tailscale, and the one at home. Takes a few seconds, on a thread of its own.

#pragma once

#include <atomic>
#include <cstdint>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace RoR {
namespace CoopDoor {

struct Result
{
    bool        open = false, shared = false;       //!< the router let us; the provider has several customers behind one address
    uint32_t    outside = 0, home = 0;              //!< 0 = not known
    std::vector<std::pair<std::string, uint32_t>> nets;     //!< other networks this PC is in
};
struct Job { std::atomic<bool> done{ false }; Result result; int port = 0; std::string url, kind; uint32_t gate = 0; };      //!< read the result when it's done, not before

std::shared_ptr<Job> Open(int port);
void                 Close(std::shared_ptr<Job> job);       //!< the router can forget it
uint32_t             Home();                                //!< the address other machines in the same house know this one by
std::string          Dotted(uint32_t ip);
void                 Ask(Job& job, uint32_t me);            //!< the work itself, waits for the router

} // namespace CoopDoor
} // namespace RoR
