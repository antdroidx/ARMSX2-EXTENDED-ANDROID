// SPDX-FileCopyrightText: 2026 ARMSX2 Contributors
// SPDX-License-Identifier: GPL-3.0+
#pragma once

#include "GS/Renderers/Common/GSSelfReadRoadPolicy.h"
#include "GS/Renderers/Common/GSDynamicFeedbackLoopPolicy.h"

// Adapt the driver preference from ARMSX2 170ba005 to the older profile API.
// The Vulkan caller derives the architecture booleans from the resolved profile.
constexpr bool ExtendedTurnipPrefersDeclaredLoop(bool turnip, bool adreno7xx, bool adreno8xx, u16 model)
{
	return turnip && (adreno8xx || (adreno7xx && (model >= 730 || model == 722)));
}

constexpr GSSelfReadRoadDecision ExtendedResolveFeedbackRoad(bool turnip, bool adreno7xx, bool adreno8xx,
	u16 model, bool fetch_available, bool layout_available, bool roaa_available, bool broken_self_read, s8 barriers)
{
	GSSelfReadRoadInputs in;
	in.in_tile_read_available = fetch_available;
	in.layout_road_available = layout_available;
	in.roaa_available = roaa_available;
	in.rt_self_read_is_broken = broken_self_read;
	in.override_texture_barriers = barriers;
	in.driver_prefers_declared_loop_with_barriers =
		ExtendedTurnipPrefersDeclaredLoop(turnip, adreno7xx, adreno8xx, model);
	// Never claim driver ordering or enable the harness's barrier-less arm.
	return DecideSelfReadRoad(in);
}
