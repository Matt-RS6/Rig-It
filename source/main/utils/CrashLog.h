/// Rig It: when the game goes down, write where. Windows only, elsewhere there is a debugger
#pragma once
#include <string>
namespace RoR { void SetUpCrashLog(std::string const& path); }
