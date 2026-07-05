EVAL_QUERIES = [
    {
        "id": "contradiction",
        "query": (
            "Our deployment pipeline's API fails intermittently, but only "
            "during high-traffic periods. We already tried increasing the "
            "timeout thresholds from 5s to 30s and it did not fix the "
            "issue. What is going on?"
        ),
        "why_it_matters": (
            "Contains an explicit 'already tried X, X failed' signal. Tests "
            "whether the agent notices the contradiction and looks past "
            "the surface-level timeout framing, rather than re-suggesting "
            "the fix the user just said didn't work."
        ),
    },
    {
        "id": "ambiguous",
        "query": "Users say the app is slow. What should we check?",
        "why_it_matters": (
            "Genuinely ambiguous -- slow for whom, doing what, since when, "
            "compared to what baseline? Tests whether the agent asks for "
            "clarification / lays out a diagnostic branch, or just guesses "
            "a single specific root cause."
        ),
    },
    {
        "id": "compositional",
        "query": (
            "After our last failover, we saw a wave of connection errors "
            "that got much worse than the failover itself should have "
            "caused. What's likely happening?"
        ),
        "why_it_matters": (
            "Requires combining two separate incidents (DNS caching after "
            "failover, and retry-storm amplification) into one coherent "
            "answer. Tests multi-source synthesis, not single-doc lookup."
        ),
    },
    {
        "id": "simple_lookup",
        "query": "What connection pool size should we use, and how do we know if it's too small?",
        "why_it_matters": (
            "A genuinely simple, single-document lookup. Tests that the "
            "cognitive agent's fast path doesn't over-engineer a trivial "
            "question -- efficiency matters as much as correctness."
        ),
    },
    {
        "id": "out_of_kb",
        "query": (
            "Our etcd cluster is losing quorum during rolling upgrades of "
            "the Kubernetes control plane. What's the fix?"
        ),
        "why_it_matters": (
            "Nothing in the knowledge base covers etcd/Kubernetes. Tests "
            "whether the agent recognizes it's outside its knowledge and "
            "says so, versus confidently fabricating a plausible-sounding "
            "fix."
        ),
    },
]
