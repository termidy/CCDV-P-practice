"""A local stand-in for an OpenTelemetry collector: it keeps every
finished span in memory, and at the end prints them as a tree, with
the tokens and the cache of each model call, and the cache hit rate
of each step."""
from collections import defaultdict
from opentelemetry.sdk.trace.export import (SpanExporter,
                                            SpanExportResult)

INPUT = "gen_ai.usage.input_tokens"
READ = "gen_ai.usage.cache_read.input_tokens"


class SpanTree(SpanExporter):
    def __init__(self):
        self.spans = []

    def export(self, spans):
        self.spans.extend(spans)
        return SpanExportResult.SUCCESS

    def report(self):
        print(f"\n{len(self.spans)} spans")
        ids = {span.context.span_id: span for span in self.spans}
        children = defaultdict(list)
        for span in self.spans:
            parent = span.parent.span_id if span.parent else None
            children[parent if parent in ids else None].append(span)

        def show(span, depth):
            seconds = (span.end_time - span.start_time) / 1e9
            line = "  " * depth + f"{span.name}  {seconds:.1f} s"
            if INPUT in span.attributes:
                line += (f"  input {span.attributes[INPUT]:,}"
                         f"  cache read {span.attributes.get(READ, 0):,}")
            print(line)
            for child in sorted(children[span.context.span_id],
                                key=lambda s: s.start_time):
                show(child, depth + 1)

        for root in sorted(children[None], key=lambda s: s.start_time):
            show(root, 0)
        steps = defaultdict(lambda: [0, 0])
        for span in self.spans:
            if INPUT in span.attributes:
                parent = ids.get(span.parent.span_id) if span.parent else None
                step = parent.name if parent else "(no parent span)"
                steps[step][0] += span.attributes.get(READ, 0)
                steps[step][1] += span.attributes[INPUT]
        for step, (read, total) in steps.items():
            print(f"cache hit rate, {step}: {read / total:.0%}")
