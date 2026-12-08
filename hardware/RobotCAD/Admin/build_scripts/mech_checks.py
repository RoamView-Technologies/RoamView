"""Plain geometry checks (mm, N) for the front caster springs, the drawer snap latch and the XT60 funnel.
No SolidWorks: the build scripts and tests import these to size parts before they are built."""


def spring_state(rate_n_mm, free_len, solid_len, max_load_n, installed_len, travel):
    """A compression spring installed at installed_len and compressed a further `travel`."""
    len_full = installed_len - travel
    preload = rate_n_mm * (free_len - installed_len)
    force_full = rate_n_mm * (free_len - len_full)
    solid_margin = len_full - solid_len
    return dict(preload_n=preload, force_full_n=force_full, len_full=len_full, solid_margin=solid_margin,
                load_margin_n=max_load_n - force_full,
                ok=solid_margin >= 1.0 and force_full <= max_load_n and installed_len < free_len)


def cantilever_strain(thickness, length, deflection):
    """Root strain of a straight rectangular cantilever deflected at its tip (snap-fit design formula)."""
    return 1.5 * thickness * deflection / length ** 2


def capture_ok(funnel_half_width, play, margin=0.5):
    """A funnel catches the plug if its half width covers the play plus a margin."""
    return funnel_half_width >= play + margin
