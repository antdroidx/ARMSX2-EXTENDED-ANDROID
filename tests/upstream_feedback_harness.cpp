// Production policies and command-emission methods with a counted Vulkan substitute.
#include "GS/Renderers/Common/GSExtendedFeedbackPolicy.h"
#include "GS/Renderers/Common/GSFeedbackLoopCarryPolicy.h"
#include <array>
#include <cassert>
#include <cstdio>
#include <vector>
#define pxAssert assert
enum class RenderAPI { None, Vulkan, OpenGL, D3D11, Metal };
namespace GSFastStencilShadow {
// SHADOW_POLICY
}
constexpr u32 VK_IMAGE_ASPECT_COLOR_BIT = 1, VK_IMAGE_ASPECT_DEPTH_BIT = 2;
constexpr u32 VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT = 1;
constexpr u32 VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT = 2;
constexpr u32 VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT = 4;
constexpr u32 VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT = 8;
using VkImageAspectFlags = u32;
using VkDependencyFlags = u32;
struct PS { bool read = false; bool HasColorROV() const { return false; } bool HasDepthROV() const { return false; } };
struct PipelineSelector {
    bool color = false, depth = false;
    PS ps;
    bool IsRTFeedbackLoop() const { return color; }
    bool IsTestingAndSamplingDepth() const { return depth; }
};
struct GSHWDrawConfig {
    PS ps;
    bool aliases_target = false;
    u32 indices_per_prim = 3, nindices = 18;
    const std::vector<u32>* drawlist = nullptr;
    bool IsFeedbackLoopRT(const PS& p) const { return aliases_target || p.read; }
    bool IsFeedbackLoopDepth(const PS&) const { return false; }
};
struct GSTextureVK { unsigned id; };
struct VkImageMemoryBarrier { unsigned id = 0; };
struct Command { unsigned kind, a, b; bool operator==(const Command&) const = default; };
std::vector<Command> commands;
std::vector<u32> declarations;
bool bound_dynamic = false;
bool in_pass = false;
void vkCmdSetAttachmentFeedbackLoopEnableEXT(int command_buffer, u32 aspects) {
    assert(command_buffer == 7 && bound_dynamic && in_pass);
    declarations.push_back(aspects);
}
void vkCmdPipelineBarrier(int command_buffer, u32 src, u32 dst, u32 flags,
    u32 memory_count, const void*, u32 buffer_count, const void*, u32 image_count, const VkImageMemoryBarrier* barrier) {
    assert(command_buffer == 7 && in_pass && flags == 3 && memory_count == 0 && buffer_count == 0 && image_count == 1);
    assert(dst == VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
    assert(src == (barrier->id == 1 ? VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT :
        VK_PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT | VK_PIPELINE_STAGE_LATE_FRAGMENT_TESTS_BIT));
    commands.push_back({0, barrier->id, 0});
}
namespace GSPerfMon { enum { Barriers, DrawCallsROV }; }
struct { void Put(unsigned, unsigned) {} } g_perfmon;
#define GL_PUSH(...) ((void)0)
struct GSDeviceVK {
    bool m_declare_loop_per_draw = true;
    bool m_loop_declared_in_pass = false;
    struct { bool texture_barrier = true; } m_features;
    PipelineSelector m_pipeline_selector;
    int GetCurrentCommandBuffer() const { return 7; }
    VkDependencyFlags GetFeedbackBarrierDependencyFlags() const { return 3; }
    VkImageMemoryBarrier GetColorBufferFeedbackBarrier(GSTextureVK* t) const { assert(t->id == 1); return {1}; }
    VkImageMemoryBarrier GetDepthStencilBufferFeedbackBarrier(GSTextureVK* t) const { assert(t->id == 2); return {2}; }
    void Draw(const GSHWDrawConfig& c) { Draw(c, 0, static_cast<int>(c.nindices)); }
    void Draw(const GSHWDrawConfig&, int offset, int count) { commands.push_back({1, unsigned(offset), unsigned(count)}); }
    void DeclareDrawFeedbackLoop(const GSHWDrawConfig&, const PipelineSelector&);
    void SendHWDraw(const GSHWDrawConfig&, GSTextureVK*, GSTextureVK*, bool, bool);
};
// DECLARE_METHOD
// SEND_METHOD

int main() {
    unsigned policies = 0;
    for (int arch = 0; arch < 4; arch++) for (u16 model : std::array<u16, 16>{0, 610, 650, 702, 710, 720, 722, 725, 730, 740, 750, 810, 825, 830, 840, 999})
    for (unsigned bits = 0; bits < 32; bits++) for (s8 override_barriers : std::array<s8, 3>{-1, 0, 1}) {
        const bool turnip = (bits & 1) != 0, fetch = (bits & 2) != 0, layout = (bits & 4) != 0;
        const bool roaa = (bits & 8) != 0, broken = (bits & 16) != 0;
        const bool wanted = turnip && (arch == 3 || (arch == 2 && (model == 722 || model >= 730)));
        const bool selected = wanted && layout && override_barriers == -1;
        const auto d = ExtendedResolveFeedbackRoad(turnip, arch == 2, arch == 3, model, fetch, layout, roaa, broken, override_barriers);
        const bool expected_barriers = selected || (override_barriers != 0 && !(broken && override_barriers == -1));
        const bool expected_fetch = !selected && fetch && expected_barriers;
        assert(d.texture_barrier == expected_barriers && d.in_tile_read == expected_fetch);
        assert(d.force_feedback_loop_layout == selected && d.loop_declared == selected);
        assert(!d.orders_overlapping_prims && !d.destination_alpha_loop && !d.arm_applied);
        assert(d.selected_by_driver_fact == selected);
        assert(d.road == (!expected_barriers ? GSSelfReadRoad::Copy : expected_fetch ? GSSelfReadRoad::InPassOrdered : GSSelfReadRoad::InPassBarrier));
        policies++;
    }
    for (unsigned bits = 0; bits < 128; bits++) {
        GSFeedbackLoopCarryInputs c;
        c.device_always_carries = (bits & 1) != 0;
        c.device_is_measured_vendor = (bits & 2) != 0;
        c.framebuffer_fetch = (bits & 4) != 0;
        c.feedback_loop_layout = (bits & 8) != 0;
        c.draw_needs_own_barrier = (bits & 16) != 0;
        c.draw_writes_depth = (bits & 32) != 0;
        c.declared_color_loop = (bits & 64) != 0;
        const bool expected = c.device_always_carries || (!c.draw_needs_own_barrier &&
            ((c.declared_color_loop && c.feedback_loop_layout) ||
             (c.device_is_measured_vendor && c.framebuffer_fetch && !c.feedback_loop_layout)));
        assert(CarryFeedbackLoopAcrossTargetRun(c) == expected);
        assert(CarryDepthFeedbackAcrossTargetRun(c) == (expected && !c.draw_writes_depth && !c.declared_color_loop));
    }
    for (auto api : {RenderAPI::None, RenderAPI::Vulkan, RenderAPI::OpenGL, RenderAPI::D3D11, RenderAPI::Metal})
    for (unsigned bits = 0; bits < 8; bits++) {
        const bool barrier = (bits & 1) != 0, dual = (bits & 2) != 0, declared = (bits & 4) != 0;
        assert(GSFastStencilShadow::DeviceQualifies(api, barrier, dual, declared) ==
            (api == RenderAPI::Vulkan && dual && (!barrier || declared)));
    }
    for (unsigned bits = 0; bits < 64; bits++) {
        GSDeviceVK device;
        device.m_declare_loop_per_draw = (bits & 1) != 0;
        device.m_loop_declared_in_pass = (bits & 2) != 0;
        PipelineSelector p{(bits & 4) != 0, (bits & 8) != 0, {(bits & 16) != 0}};
        GSHWDrawConfig c;
        c.aliases_target = (bits & 32) != 0;
        // The original config's shader differs from the selected alpha/multipass shader.
        c.ps.read = !p.ps.read;
        bound_dynamic = device.m_declare_loop_per_draw && (p.color || p.depth);
        in_pass = true;
        declarations.clear();
        const bool initially_declared = device.m_loop_declared_in_pass;
        device.DeclareDrawFeedbackLoop(c, p);
        if (!bound_dynamic) { assert(declarations.empty()); continue; }
        const u32 aspects = (p.color && (p.ps.read || c.aliases_target) ? 1u : 0u) | (p.depth ? 2u : 0u);
        const std::vector<u32> expected = aspects && !initially_declared ? std::vector<u32>{0, aspects} : std::vector<u32>{aspects};
        assert(declarations == expected);
        assert(device.m_loop_declared_in_pass == (initially_declared || aspects != 0));
    }
    // The first reader of successive passes must dirty the state even if the prior
    // pass ended with the same aspects. A setter that only repeats 1 would not.
    u32 driver_state = 1;
    for (int pass = 0; pass < 100; pass++) {
        GSDeviceVK device;
        PipelineSelector p{true, false, {true}};
        GSHWDrawConfig c;
        in_pass = bound_dynamic = true;
        declarations.clear();
        device.DeclareDrawFeedbackLoop(c, p);
        bool untiled = false;
        for (u32 value : declarations) {
            if (driver_state != value && value != 0) untiled = true;
            driver_state = value;
        }
        assert(untiled);
    }
    // Actual SendHWDraw must keep one barrier per overlapping primitive group.
    const std::vector<u32> groups{2, 1, 3};
    GSTextureVK color{1}, depth{2};
    unsigned command_cases = 0;
    for (unsigned bits = 0; bits < 32; bits++) {
        GSDeviceVK device;
        device.m_features.texture_barrier = (bits & 1) != 0;
        GSHWDrawConfig c;
        c.drawlist = &groups;
        const bool has_color = (bits & 2) != 0, has_depth = (bits & 4) != 0;
        const bool one = (bits & 8) != 0, full = (bits & 16) != 0;
        commands.clear(); in_pass = true;
        device.SendHWDraw(c, has_color ? &color : nullptr, has_depth ? &depth : nullptr, one, full);
        std::vector<Command> expected;
        const auto barriers = [&]() { if (has_color) expected.push_back({0, 1, 0}); if (has_depth) expected.push_back({0, 2, 0}); };
        if (!device.m_features.texture_barrier) expected.push_back({1, 0, 18});
        else if (full) {
            unsigned offset = 0;
            for (u32 primitives : groups) { barriers(); const u32 count = primitives * 3; expected.push_back({1, offset, count}); offset += count; }
        } else { if (one) barriers(); expected.push_back({1, 0, 18}); }
        assert(commands == expected);
        command_cases++;
    }
    std::printf("Feedback: %u route comparisons, carry/shadow exclusions, dynamic declarations and pass resets, %u production barrier command traces passed\n", policies, command_cases);
}
