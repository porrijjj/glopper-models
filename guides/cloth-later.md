# Cloth: Materials, Rigging and LODs

Covers texturing, rigging and making LODs for garments, wraps, straps and footwear.

## Materials

Cut texture seams behind straps and where nobody looks. Paint a small weave repeated evenly, separate from folds; note velvet, silk and two-sided cloth in `material-notes.md`, since velvet and silk need engine help.

**Check:** Confirm weave is even and separate from folds and special or two-sided cloth shaders are noted.

## Rigging

Cloth lying on skin copies weights from the skin right beneath it—from that body part only, never from the other arm or leg. Give loose cloth like a scarf or skirt a short chain of bones for swing; real cloth simulation belongs to the game.

**Check:** Check for skin coming through at elbows, knees, seat and shoulders, and confirm a long coat or skirt clears the legs at their widest step.

## LODs

Drop hidden inner cloth first before thinning the outer outline.
