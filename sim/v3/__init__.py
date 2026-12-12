"""MARROW V3 - fused heart, lean bones. Every module here builds and simulates the V3 manifold, so the generation
is set before anything in design/ is imported (design/params.py reads it once, at import)."""
import os

os.environ["MARROW_GEN"] = "v3"
