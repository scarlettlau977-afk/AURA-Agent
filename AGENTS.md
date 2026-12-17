# AURA-Agent phase workflow

At the end of each phase, update the learning notes and run the relevant tests.
Review the diff and stage only files belonging to that phase. Keep secrets and
unrelated work out of the commit.

After verification, commit and push the phase to origin/main automatically.
Use the GitHub noreply address for public commits. Never force-push.
Verify that the remote branch matches the local commit and report the commit
link and test results. If verification or publishing fails, report the blocker.

Wait for the owner's confirmation before starting the next phase.
