# Matrix-chain fault injection

The experiment changed the DP split cost for a candidate cut from
`dims[left] * dims[cut + 1] * dims[right + 1]` to
`dims[left] * dims[cut] * dims[right + 1]` in an isolated copy of the committed
source. The exhaustive reference retained the correct formula.

```bash
python3 -m unittest tests.test_saad_chains_sites.ChainsAndSitesTests.test_chain_scalar_cost_and_bracketing
```

The mutated run exited with code 1 and reported:

```text
FAIL: test_chain_scalar_cost_and_bracketing
AssertionError: 21375 != 15125
FAILED (failures=1)
```

Restoring the committed file and rerunning the same test produced
`Ran 1 test` and `OK`. The restored file matched the checked-out source
byte for byte.
