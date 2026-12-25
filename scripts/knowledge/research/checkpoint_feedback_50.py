"""Publish the documentation review of hair curves and their attachments."""

from checkpoint_render_study import publish


if __name__ == '__main__':
    publish(50, {'scope': 'Blender 5.2 documentation review'}, None,
            reviewed_on='2026-12-09', expected_pages=32, expected_figures=1, rendered=False,
            summary='Thirty-two priority hair curve articles and one figure on generation, binding, grooming and radius.')
