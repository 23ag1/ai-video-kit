#!/bin/zsh
# renders the phase-1 styleframes (1920x1080) into styleframes/
cd ~/films/showcase
S=styleframes
r(){ node render.mjs "$@" | tail -1; }
r ink 3.2 $S/01_ink.png
r inkglyph 0 $S/02_ink-to-glyph.png 1920 1080 "p=.5"
r birds 14 $S/03_murmuration.png
r icecut 11 $S/04_icecut-midcut.png 1920 1080 "p=.5"
r type 3 $S/05_type-behind-car.png
r wall 0 $S/06_ornament-wall.png
r cap 0 $S/07_gold-relief.png 1920 1080 "src=gold&fx=.494&fy=.505&zoom=1.85"
r cap 0 $S/08_pins.png 1920 1080 "src=pins&grade=1&zoom=1.1"
r exploded 0 $S/09_exploded-layers.png
r cloth 4 $S/10_cloth.png
r ink 3.2 $S/11_ink-relief.png 1920 1080 "mode=1"
r cap 0 $S/12_ink-wash-painting.png 1920 1080 "src=inkwash"
r crt 0 $S/13_crt.png
r cap 0 $S/14_brush-lettering.png 1920 1080 "src=generative"
r cap 0 $S/15_swarm.png 1920 1080 "src=swarm&grade=1&c=1.2"
r sound 1.1 $S/16_sound-reactive.png
r cap 0 $S/17_aura_NEEDS_YES.png 1920 1080 "src=aura"
r mark 0 $S/18_end-mark.png
