"""Scaling models with LABELLED coefficients. Fit sigma and kappa to your own measurements before trusting them."""


def linear(n, per_node):
    return per_node * n


def amdahl(n, per_node, serial):
    """A fraction `serial` of the work cannot be parallelised."""
    return per_node / (serial + (1 - serial) / n)


def usl(n, per_node, sigma, kappa):
    """Universal Scalability Law: sigma = contention (queueing on shared parts), kappa = coherency
    (nodes coordinating with each other). Throughput can fall after a peak."""
    return per_node * n / (1 + sigma * (n - 1) + kappa * n * (n - 1))
