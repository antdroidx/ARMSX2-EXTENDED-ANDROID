"""Adapt upstream 170ba005's barrier-kept Turnip feedback path to the pinned fork.

Includes dynamic declarations, render-pass flag compatibility, color-only carry,
and depth/fast-shadow consumers. It does not enable driver-ordered/no-barrier reads.
"""
from pathlib import Path
from patch_conservative_gs import function

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    'pcsx2/GS/Renderers/Vulkan/GSDeviceVK.cpp',
    'pcsx2/GS/Renderers/Vulkan/GSDeviceVK.h',
    'pcsx2/GS/Renderers/Vulkan/VKEntryPoints.inl',
    'pcsx2/GS/Renderers/Common/GSFeedbackLoopCarryPolicy.h',
    'pcsx2/GS/Renderers/Common/GSFastStencilShadow.h',
)
HEADERS = ('GSSelfReadRoadPolicy.h', 'GSDynamicFeedbackLoopPolicy.h', 'GSExtendedFeedbackPolicy.h')

RESOLVE = '''	const bool extended_turnip_driver = GetMobileDriverProfile().driver == MobileGpuDriver::MesaTurnip;
	const GSSelfReadRoadDecision extended_feedback_road = ExtendedResolveFeedbackRoad(
		extended_turnip_driver, mobile_profile.gpu.architecture == MobileGpuArchitecture::Adreno7xx,
		mobile_profile.gpu.architecture == MobileGpuArchitecture::Adreno8xx, mobile_profile.gpu.model_number,
		fetch_decision.enabled, m_optional_extensions.vk_ext_attachment_feedback_loop_layout,
		m_optional_extensions.vk_ext_rasterization_order_attachment_access,
		rt_self_read_is_broken, GSConfig.OverrideTextureBarriers);
	// Resolved before image, descriptor and pipeline creation; never changed live.
	m_force_feedback_loop_layout = extended_feedback_road.force_feedback_loop_layout;
	m_features.framebuffer_fetch = extended_feedback_road.in_tile_read;
	m_features.texture_barrier = extended_feedback_road.texture_barrier;
	GSDynamicFeedbackLoopInputs extended_declaration;
	extended_declaration.layout_road_live = m_force_feedback_loop_layout;
	extended_declaration.device_measured = extended_turnip_driver;
	extended_declaration.dynamic_state_available =
		m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state &&
		vkCmdSetAttachmentFeedbackLoopEnableEXT != nullptr;
	m_declare_loop_per_draw = GSDeclaresLoopPerDraw(extended_declaration);
	if (m_force_feedback_loop_layout)
	{
		Console.WriteLn("Extended feedback: Turnip declared color loop; barriers KEPT; declaration=%s; depth feedback OFF.",
			m_declare_loop_per_draw ? "dynamic per draw" : "pipeline create flag");
		if (GSLoopSpellingFallsBackToCreateFlag(extended_declaration))
			Console.Warning("Extended feedback: dynamic declaration unavailable; pipeline-flag fallback may be slower.");
	}
'''

DECLARE = '''void GSDeviceVK::DeclareDrawFeedbackLoop(const GSHWDrawConfig& config, const PipelineSelector& pipe)
{
	if (!m_declare_loop_per_draw || (!pipe.IsRTFeedbackLoop() && !pipe.IsTestingAndSamplingDepth()))
		return;
	VkImageAspectFlags aspects = 0;
	if (pipe.IsRTFeedbackLoop() && config.IsFeedbackLoopRT(pipe.ps))
		aspects |= VK_IMAGE_ASPECT_COLOR_BIT;
	if (pipe.IsTestingAndSamplingDepth())
		aspects |= VK_IMAGE_ASPECT_DEPTH_BIT;
	// Set after every successful pipeline bind. A pass's first reader writes zero
	// first so Mesa marks unchanged state dirty and untiles this pass as well.
	const GSLoopEnableWrites writes = GSLoopEnableWritesForDraw(aspects, m_loop_declared_in_pass);
	for (u32 i = 0; i < writes.count; i++)
		vkCmdSetAttachmentFeedbackLoopEnableEXT(GetCurrentCommandBuffer(), writes.values[i]);
	if (aspects != 0)
		m_loop_declared_in_pass = true;
}

'''


def replace(source, old, new, count=1):
    if source.count(old) != count:
        raise RuntimeError('Feedback backport source drift: ' + old[:110])
    return source.replace(old, new)


def edit_function(source, signature, old, new, count=1):
    body = function(source, signature)
    return replace(source, body, replace(body, old, new, count))


def patch(root=Path('.')):
    source = {p: (root / p).read_text(encoding='utf-8') for p in FILES}
    cpp, header, entry, carry, shadow = FILES
    s = source[cpp]
    s = replace(s, '#include "GS/Renderers/Common/GSFeedbackLoopCarryPolicy.h"',
                '#include "GS/Renderers/Common/GSFeedbackLoopCarryPolicy.h"\n#include "GS/Renderers/Common/GSExtendedFeedbackPolicy.h"')
    # Extension advertisement, pre-create feature probe/enable, and post-create reconcile.
    anchor = '\t\tSupportsExtension(VK_EXT_ATTACHMENT_FEEDBACK_LOOP_LAYOUT_EXTENSION_NAME, false);'
    s = replace(s, anchor, anchor + '''
	m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state =
		m_optional_extensions.vk_ext_attachment_feedback_loop_layout && IsDeviceAdreno() &&
		SupportsExtension(VK_EXT_ATTACHMENT_FEEDBACK_LOOP_DYNAMIC_STATE_EXTENSION_NAME, false);''')
    anchor = ('\tVkPhysicalDeviceAttachmentFeedbackLoopLayoutFeaturesEXT attachment_feedback_loop_feature = {\n'
              '\t\tVK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ATTACHMENT_FEEDBACK_LOOP_LAYOUT_FEATURES_EXT};')
    s = replace(s, anchor, anchor + '''
	VkPhysicalDeviceAttachmentFeedbackLoopDynamicStateFeaturesEXT feedback_dynamic_feature = {
		VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ATTACHMENT_FEEDBACK_LOOP_DYNAMIC_STATE_FEATURES_EXT};''', 2)
    anchor = ('\t\tVkPhysicalDeviceAttachmentFeedbackLoopLayoutFeaturesEXT probe_afl = {\n'
              '\t\t\tVK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ATTACHMENT_FEEDBACK_LOOP_LAYOUT_FEATURES_EXT};')
    s = replace(s, anchor, anchor + '''
		VkPhysicalDeviceAttachmentFeedbackLoopDynamicStateFeaturesEXT probe_feedback_dynamic = {
			VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ATTACHMENT_FEEDBACK_LOOP_DYNAMIC_STATE_FEATURES_EXT};''')
    anchor = '\t\t\tVulkan::AddPointerToChain(&probe, &probe_afl);'
    s = replace(s, anchor, anchor + '''
		if (m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state)
			Vulkan::AddPointerToChain(&probe, &probe_feedback_dynamic);''')
    anchor = '\t\t\t\tprobe_afl.attachmentFeedbackLoopLayout == VK_TRUE);'
    s = replace(s, anchor, anchor + '''
		m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state =
			m_optional_extensions.vk_ext_attachment_feedback_loop_layout &&
			keep("VK_EXT_attachment_feedback_loop_dynamic_state",
				m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state,
				probe_feedback_dynamic.attachmentFeedbackLoopDynamicState == VK_TRUE);''')
    anchor = '\t\tVulkan::AddPointerToChain(&device_info, &attachment_feedback_loop_feature);\n\t}'
    s = replace(s, anchor, anchor + '''
	if (m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state)
	{
		feedback_dynamic_feature.attachmentFeedbackLoopDynamicState = VK_TRUE;
		Vulkan::AddPointerToChain(&device_info, &feedback_dynamic_feature);
	}''')
    anchor = '\t\tVulkan::AddPointerToChain(&features2, &attachment_feedback_loop_feature);'
    s = replace(s, anchor, anchor + '''
	if (m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state)
		Vulkan::AddPointerToChain(&features2, &feedback_dynamic_feature);''')
    anchor = '\tm_use_push_descriptors = m_optional_extensions.vk_khr_push_descriptor;'
    s = replace(s, anchor, '''	m_optional_extensions.vk_ext_attachment_feedback_loop_dynamic_state &=
		(feedback_dynamic_feature.attachmentFeedbackLoopDynamicState == VK_TRUE) &&
		m_optional_extensions.vk_ext_attachment_feedback_loop_layout;

''' + anchor)
    # Replace exactly the old feature assignments; retain all unrelated GPU policy.
    anchor = ('\tm_features.framebuffer_fetch = fetch_decision.enabled;\n'
              '\tm_features.texture_barrier = GSConfig.OverrideTextureBarriers != 0;')
    s = replace(s, anchor, RESOLVE.rstrip())
    s = replace(s, 'if (rt_self_read_is_broken && GSConfig.OverrideTextureBarriers < 0)',
                'if (rt_self_read_is_broken && GSConfig.OverrideTextureBarriers < 0 && !m_force_feedback_loop_layout)')
    # The layout path must not get the input-attachment raster-order subpass flag.
    s = replace(s, '(key.color_feedback_loop && m_optional_extensions.vk_ext_rasterization_order_attachment_access) ?',
                '(key.color_feedback_loop && m_optional_extensions.vk_ext_rasterization_order_attachment_access && !UseFeedbackLoopLayout()) ?')
    s = replace(s, 'GSFastStencilShadow::DeviceQualifies(GetRenderAPI(), m_features.texture_barrier, m_features.dual_source_blend);',
                'GSFastStencilShadow::DeviceQualifies(GetRenderAPI(), m_features.texture_barrier, m_features.dual_source_blend, m_force_feedback_loop_layout);')
    anchor = '\tm_features.aa1 = GSConfig.HWAA1 && m_features.vs_expand && m_features.feedback_loops();'
    s = replace(s, anchor, '''	// Color barriers do not license Adreno's unverified depth self-read.
	if (m_force_feedback_loop_layout)
		m_features.depth_feedback = false;
''' + anchor)
    # Carry only the color layout onto non-readers, with readers' barriers intact.
    s = replace(s, '\t\tcarry.feedback_loop_layout = UseFeedbackLoopLayout();',
                '\t\tcarry.feedback_loop_layout = UseFeedbackLoopLayout();\n\t\tcarry.declared_color_loop = m_force_feedback_loop_layout && m_features.texture_barrier;')
    # Only TFX pipelines that used create flags get the new dynamic state.
    anchor = '''	if (UseFeedbackLoopLayout())
	{
		if (p.IsRTFeedbackLoop())
			gpb.AddPipelineFlags(VK_PIPELINE_CREATE_COLOR_ATTACHMENT_FEEDBACK_LOOP_BIT_EXT);
		if (p.IsTestingAndSamplingDepth())
			gpb.AddPipelineFlags(VK_PIPELINE_CREATE_DEPTH_STENCIL_ATTACHMENT_FEEDBACK_LOOP_BIT_EXT);
	}'''
    replacement = '''	if (UseFeedbackLoopLayout())
	{
		if (m_declare_loop_per_draw)
		{
			if (p.IsRTFeedbackLoop() || p.IsTestingAndSamplingDepth())
				gpb.AddDynamicState(VK_DYNAMIC_STATE_ATTACHMENT_FEEDBACK_LOOP_ENABLE_EXT);
		}
		else
		{
			if (p.IsRTFeedbackLoop())
				gpb.AddPipelineFlags(VK_PIPELINE_CREATE_COLOR_ATTACHMENT_FEEDBACK_LOOP_BIT_EXT);
			if (p.IsTestingAndSamplingDepth())
				gpb.AddPipelineFlags(VK_PIPELINE_CREATE_DEPTH_STENCIL_ATTACHMENT_FEEDBACK_LOOP_BIT_EXT);
		}
	}'''
    s = replace(s, anchor, replacement)
    # Declare after every successful bind, including alpha/multipass and shadow draws.
    s = replace(s, '\tif (BindDrawPipeline(pipe))\n\t\tDraw(config);',
                '\tif (BindDrawPipeline(pipe))\n\t{\n\t\tDeclareDrawFeedbackLoop(config, pipe);\n\t\tDraw(config);\n\t}')
    anchor = '''	if (BindDrawPipeline(pipe))
		SendHWDraw(config, pipe.IsRTFeedbackLoop() ? draw_rt : nullptr, pipe.IsDepthFeedbackLoop() ? draw_ds : nullptr,
			config.require_one_barrier, config.require_full_barrier);'''
    s = replace(s, anchor, '''	if (BindDrawPipeline(pipe))
	{
		DeclareDrawFeedbackLoop(config, pipe);
		SendHWDraw(config, pipe.IsRTFeedbackLoop() ? draw_rt : nullptr, pipe.IsDepthFeedbackLoop() ? draw_ds : nullptr,
			config.require_one_barrier, config.require_full_barrier);
	}''')
    s = replace(s, '\t\tif (BindDrawPipeline(pipe))\n\t\t{',
                '\t\tif (BindDrawPipeline(pipe))\n\t\t{\n\t\t\tDeclareDrawFeedbackLoop(config, pipe);', 2)
    s = replace(s, '\tm_current_render_pass = rp;',
                '\tm_current_render_pass = rp;\n\tm_loop_declared_in_pass = false;', 2)
    anchor = 'void GSDeviceVK::SendHWDraw('
    s = replace(s, anchor, DECLARE + anchor)
    source[cpp] = s
    s = source[header]
    s = replace(s, '\t\tbool vk_ext_attachment_feedback_loop_layout : 1;',
                '\t\tbool vk_ext_attachment_feedback_loop_layout : 1;\n\t\tbool vk_ext_attachment_feedback_loop_dynamic_state : 1;')
    anchor = '\t\t       !m_optional_extensions.vk_ext_rasterization_order_attachment_access;'
    s = replace(s, anchor, '\t\t       (m_force_feedback_loop_layout || !m_optional_extensions.vk_ext_rasterization_order_attachment_access);')
    anchor = '\tVkInstance m_instance = VK_NULL_HANDLE;'
    s = replace(s, anchor, '''	bool m_force_feedback_loop_layout = false;
	bool m_declare_loop_per_draw = false;
	bool m_loop_declared_in_pass = false;
''' + anchor)
    anchor = '\tbool BindDrawPipeline(const PipelineSelector& p);'
    s = replace(s, anchor, anchor + '\n\tvoid DeclareDrawFeedbackLoop(const GSHWDrawConfig& config, const PipelineSelector& pipe);')
    source[header] = s
    anchor = 'VULKAN_DEVICE_ENTRY_POINT(vkCmdSetBlendConstants, true)'
    source[entry] = replace(source[entry], anchor, anchor + '\nVULKAN_DEVICE_ENTRY_POINT(vkCmdSetAttachmentFeedbackLoopEnableEXT, false)')
    s = source[carry]
    s = replace(s, '\tbool draw_writes_depth = false;', '\tbool draw_writes_depth = false;\n\tbool declared_color_loop = false; // Upstream layout-road NonReaders carry.')
    anchor = '\tif (!in.device_is_measured_vendor || !in.framebuffer_fetch || in.feedback_loop_layout)'
    s = replace(s, anchor, '\tif (in.declared_color_loop && in.feedback_loop_layout)\n\t\treturn !in.draw_needs_own_barrier;\n\n' + anchor)
    s = replace(s, 'return CarryFeedbackLoopAcrossTargetRun(in) && !in.draw_writes_depth;',
                'return CarryFeedbackLoopAcrossTargetRun(in) && !in.draw_writes_depth && !in.declared_color_loop;')
    source[carry] = s
    s = source[shadow]
    s = replace(s, 'DeviceQualifies(RenderAPI api, bool texture_barrier, bool dual_source_blend)',
                'DeviceQualifies(RenderAPI api, bool texture_barrier, bool dual_source_blend, bool declared_loop = false)')
    s = replace(s, 'return api == RenderAPI::Vulkan && !texture_barrier && dual_source_blend;',
                'return api == RenderAPI::Vulkan && (!texture_barrier || declared_loop) && dual_source_blend;')
    source[shadow] = s
    for name in HEADERS:
        dest = 'pcsx2/GS/Renderers/Common/' + name
        if (root / dest).exists():
            raise RuntimeError('Feedback header already exists: ' + dest)
        source[dest] = (ROOT / 'patches/upstream-feedback' / name).read_text(encoding='utf-8')
    # Validate every anchor before writing any source or copied header.
    for path, contents in source.items():
        (root / path).write_text(contents, encoding='utf-8')


if __name__ == '__main__':
    patch()
    print('Turnip 722/730+ and 8xx: declared color feedback, per-draw barriers retained, optional dynamic declaration, depth feedback disabled')
