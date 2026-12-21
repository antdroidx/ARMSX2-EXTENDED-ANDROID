"""Check the complete feedback wiring and execute production policy/commands."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
from patch_conservative_gs import function
from patch_upstream_feedback import DECLARE, RESOLVE, HEADERS

ROOT = Path(__file__).resolve().parents[1]


def generate(root, output):
    cpp = (root / 'pcsx2/GS/Renderers/Vulkan/GSDeviceVK.cpp').read_text(encoding='utf-8')
    header = (root / 'pcsx2/GS/Renderers/Vulkan/GSDeviceVK.h').read_text(encoding='utf-8')
    assert RESOLVE.rstrip() in cpp and DECLARE in cpp
    assert 'm_force_feedback_loop_layout || !m_optional_extensions.vk_ext_rasterization_order_attachment_access' in header
    assert 'bool m_force_feedback_loop_layout = false;' in header
    # PipelineSelector is nested; parameter declarations cannot precede its type.
    assert header.index('struct alignas(8) PipelineSelector') < header.index('void DeclareDrawFeedbackLoop(')
    assert 'vkCmdSetAttachmentFeedbackLoopEnableEXT != nullptr' in cpp
    assert cpp.count('DeclareDrawFeedbackLoop(config, pipe);') == 4
    # Every bind of these TFX selectors is followed by the declaration, including
    # secondary alpha/multipass and the shadow helper; never before the bind.
    import re
    sites = re.findall(r'if \(BindDrawPipeline\(pipe\)\)\s*\{\s*(\w+)\(', cpp)
    assert sites == ['DeclareDrawFeedbackLoop'] * 4, sites
    assert cpp.count('m_loop_declared_in_pass = false;') == 2
    for signature in ['void GSDeviceVK::BeginRenderPass(', 'void GSDeviceVK::BeginClearRenderPass(VkRenderPass rp, const GSVector4i& rect, const VkClearValue*']:
        body = function(cpp, signature)
        assert body.index('m_loop_declared_in_pass = false;') < body.index('vkCmdBeginRenderPass(')
    create = function(cpp, 'bool GSDeviceVK::CreateDevice(')
    assert 'probe_feedback_dynamic.attachmentFeedbackLoopDynamicState == VK_TRUE' in create
    assert create.index('probe_feedback_dynamic.attachmentFeedbackLoopDynamicState == VK_TRUE') < create.index('feedback_dynamic_feature.attachmentFeedbackLoopDynamicState = VK_TRUE') < create.index('vkCreateDevice(')
    assert 'Vulkan::AddPointerToChain(&probe, &probe_feedback_dynamic);' in create
    assert 'Vulkan::AddPointerToChain(&device_info, &feedback_dynamic_feature);' in create
    process = function(cpp, 'bool GSDeviceVK::ProcessDeviceExtensions()')
    assert 'Vulkan::AddPointerToChain(&features2, &feedback_dynamic_feature);' in process
    assert 'feedback_dynamic_feature.attachmentFeedbackLoopDynamicState == VK_TRUE' in process
    assert 'VULKAN_DEVICE_ENTRY_POINT(vkCmdSetAttachmentFeedbackLoopEnableEXT, false)' in (root / 'pcsx2/GS/Renderers/Vulkan/VKEntryPoints.inl').read_text()
    assert '(key.color_feedback_loop && m_optional_extensions.vk_ext_rasterization_order_attachment_access && !UseFeedbackLoopLayout())' in cpp
    assert 'if (m_force_feedback_loop_layout)\n\t\tm_features.depth_feedback = false;' in cpp
    assert 'm_features.framebuffer_fetch_orders_overlap = m_features.framebuffer_fetch;' in cpp
    assert 'carry.declared_color_loop = m_force_feedback_loop_layout && m_features.texture_barrier;' in cpp
    assert 'm_features.dual_source_blend, m_force_feedback_loop_layout);' in cpp
    pipeline = function(cpp, 'VkPipeline GSDeviceVK::CreateTFXPipeline(')
    assert 'if (m_declare_loop_per_draw)' in pipeline
    assert 'if (p.IsRTFeedbackLoop() || p.IsTestingAndSamplingDepth())\n\t\t\t\tgpb.AddDynamicState(VK_DYNAMIC_STATE_ATTACHMENT_FEEDBACK_LOOP_ENABLE_EXT);' in pipeline
    # The primitive splitting and Vulkan feedback masks are the pinned originals.
    fixtures = json.loads((ROOT / 'tests/feedback_original_bodies.json').read_text())
    for signature, digest in fixtures.items():
        assert hashlib.sha256(function(cpp, signature).encode()).hexdigest() == digest, signature
    common = output / 'GS/Renderers/Common'
    common.mkdir(parents=True)
    for name in HEADERS:
        actual = (root / 'pcsx2/GS/Renderers/Common' / name).read_text(encoding='utf-8')
        assert actual == (ROOT / 'patches/upstream-feedback' / name).read_text(encoding='utf-8')
        (common / name).write_text(actual, encoding='utf-8')
    carry = (root / 'pcsx2/GS/Renderers/Common/GSFeedbackLoopCarryPolicy.h').read_text(encoding='utf-8')
    (common / 'GSFeedbackLoopCarryPolicy.h').write_text(carry, encoding='utf-8')
    # The two policy headers only need these scalar aliases, not the emulator's
    # platform defines. The command harness substitutes Vulkan; it is not a GPU run.
    (output / 'common').mkdir()
    (output / 'common/Pcsx2Types.h').write_text('#pragma once\n#include <cstdint>\nusing u8=uint8_t; using u16=uint16_t; using u32=uint32_t; using s8=int8_t;\n')
    (output / 'common/Pcsx2Defs.h').write_text('#pragma once\n#include "Pcsx2Types.h"\n')
    shadow = (root / 'pcsx2/GS/Renderers/Common/GSFastStencilShadow.h').read_text(encoding='utf-8')
    harness = (ROOT / 'tests/upstream_feedback_harness.cpp').read_text()
    harness = harness.replace('// SHADOW_POLICY', function(shadow, 'constexpr bool DeviceQualifies('))
    harness = harness.replace('// DECLARE_METHOD', function(cpp, 'void GSDeviceVK::DeclareDrawFeedbackLoop('))
    harness = harness.replace('// SEND_METHOD', function(cpp, 'void GSDeviceVK::SendHWDraw('))
    target = output / 'feedback.cpp'
    target.write_text(harness, encoding='utf-8')
    return target


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        cpp = generate(Path('.'), directory)
        exe = directory / 'feedback'
        subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined',
                        '-fno-omit-frame-pointer', '-I', str(directory), str(cpp), '-o', str(exe)], check=True)
        subprocess.run([str(exe)], check=True, timeout=30)
    print('Feedback policy and production Vulkan command traces passed; physical-driver pixels/performance still require testing')
