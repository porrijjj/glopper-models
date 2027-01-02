# Bending: neutral pose and movement

Covers movement references and the neutral pose of any moving model—person, animal or machine—across References, Blockout and Refinement.

## References

- **Extreme movement:** gather real **Study** pictures (video frames count) covering the hardest things the body can do—not just a few. Body type or design may differ; they show how movement looks and never set joint limits (which come from the request). Note in `notes.md` what each picture shows (joint or part, direction) so Game mesh and Rigging can match it to a pose, and name any movement you could not find.
  - **Moving face:** wide yawn or roar, eyes shut tight, strong expressions (laughing, anger, fear), close enough to read cheeks, lids and neck.
  - **Whole body, longest and most folded:** stretching, running at full reach and gathered, crouching, twisting (yoga, dance and gymnastics for people; sprinting, leaping, stretching after sleep and yawning for animals).
  - **Big joints near their ends** from a readable side: shoulders with raised arms, hips, spine, neck, hands or paws.
  - **Worn or hanging parts:** the same movements in similar clothes or coat where pictures exist.
  - **Machines:** moving parts at both ends of their travel.
  - **Sources:** Wikimedia Commons category pages named after the movement (such as *Women crouching*, *Yawning people* or yoga pose names), iNaturalist for wild animals, and Openverse (a few searches a day without an account).
- Note each design picture's pose in `notes.md`.
- **Pose is not shape:** when a photo differs from neutral, compare part by part or on a posed copy; never bend the neutral model.

**Check:** Confirm a moving model's real extreme-movement pictures cover its main movements, with `notes.md` naming what each shows and what was not found. Fail clear gaps (no face movement on a talking character, no raised arms on a person); one missing small joint is no reason to fail.

## Blockout and Refinement: neutral pose

Every skeletal mesh keeps its neutral pose from round 1 through Rigging, whatever its pictures show; a closed fist, or an arm or wing against the body, cannot be rigged.

- **People and humanoids:** straight facing front, even weight, upright neck and head, arms in an A, elbows and knees slightly bent, hands open with fingers apart, feet flat forward, calm face with resting mouth.
- **Animals:** standing evenly on all legs, head and tail relaxed.
- **Wings:** held out to both sides, level and almost fully open, clear of the body and legs, even if the animal mostly stands with them folded. Folding them is a pose for Rigging.
- **Machines:** joints centered or at rest.
- **Held objects:** held or carried items (staff, cup) stand free as separate parts touching no hand. Worn parts (belt, bag on strap, hat) sit where worn.
- **Another rest pose:** allowed only if named by the user or project, or shown as a clean modeling rest pose.

**Check:** Weigh the neutral pose by eye with no fixed arm angle, and confirm with `glopper tool part-contacts` that held objects touch no hand. Separate pose faults from shape faults when photos differ.
