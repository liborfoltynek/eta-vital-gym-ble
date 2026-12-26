# Pre-publication checklist

- [ ] Set the GitHub username and URLs in the manifest (run Set-RepositoryOwner.ps1 or edit it directly).
- [ ] Create a public GitHub repository with description and relevant HACS/Home Assistant topics.
- [ ] Validate actual pairing/discovery, manual configuration, options/reload, unload and restart in a real HA instance.
- [ ] Check that no existing YAML platform is still configured when migrating.
- [ ] Check active mobile app conflict and that repeated identical-weight weigh-ins update the timestamp.
- [ ] Verify missing impedance clears estimates and test a different user profile.
- [ ] Verify HACS and Hassfest actions pass without ignores.
- [ ] Create a GitHub release with a matching manifest version.
- [ ] Recruit additional users via the HACS custom repository route.
- [ ] Complete any current brands/metadata requirements and submit a PR to hacs/default when ready.
