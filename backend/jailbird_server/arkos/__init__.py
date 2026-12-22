"""ARKOS: what a person sees on an ARK device. The backend (and later each Pi post) serves the same screens to any
browser on the home network; the ARK app on a jailbroken device is a shell around them (docs/ARKOS.md).

Slice 1 (this package): the home board, the network area and the day log, at the Basic level only: HTML 4 tables,
no scripts, no style sheets a 2012 browser cannot draw, on both listeners (devices below iOS 10 cannot validate
the home certificate chain, so they read these pages over the legacy HTTP listener).
"""
