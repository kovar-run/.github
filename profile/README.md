<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/kovar-logo-horizontal-reversed.svg">
    <img alt="Kovar" src="assets/kovar-logo-horizontal.svg" width="380">
  </picture>
</p>

<h3 align="center">The Kovar Programming Language</h3>
<p align="center"><strong>Systems-level power. Application-level simplicity.</strong><br>Human-readable. Machine-verifiable. Native by design.</p>

Kovar is a compiled, memory-safe language for backend services, cloud infrastructure, CLI tools and performance-sensitive systems on CPU and GPU servers. It is being built in stages. The spec and the books come first, and the compiler runs its first programs; there is no release yet.

<!-- repositories: written by .dev/flow/readme.py -->

| Repository | What it is for | Needs |
|---|---|---|
| [`kovar`](https://github.com/kovar-run/kovar) | Both compilers, the runtime, everything behind the `kovar` command, and the build plan | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance), [`std`](https://github.com/kovar-run/std), [`benchmarks`](https://github.com/kovar-run/benchmarks) |
| [`std`](https://github.com/kovar-run/std) | The standard library: its design and its source | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance), [`kovar`](https://github.com/kovar-run/kovar) |
| [`spec`](https://github.com/kovar-run/spec) | The normative text, the grammar, the tables and the reference parser | none |
| [`conformance`](https://github.com/kovar-run/conformance) | Tests that hold for every compiler, and the established suites for std and batteries | [`spec`](https://github.com/kovar-run/spec), [`kovar`](https://github.com/kovar-run/kovar) |
| [`verification`](https://github.com/kovar-run/verification) | TLA+ models and Lean proofs | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance) |
| [`batteries`](https://github.com/kovar-run/batteries) | Every `@kovar/…` package that is not std and not a framework | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance), [`std`](https://github.com/kovar-run/std), [`kovar`](https://github.com/kovar-run/kovar) |
| [`frameworks`](https://github.com/kovar-run/frameworks) | The application frameworks `@kovar/app`, `server`, `ui`, `webapp`, `mobile` and `desktop` | [`batteries`](https://github.com/kovar-run/batteries), [`std`](https://github.com/kovar-run/std), [`kovar`](https://github.com/kovar-run/kovar), [`book`](https://github.com/kovar-run/book), [`conformance`](https://github.com/kovar-run/conformance) |
| [`registry`](https://github.com/kovar-run/registry) | The package registry: server, index, mirror and web pages | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance), [`std`](https://github.com/kovar-run/std), [`kovar`](https://github.com/kovar-run/kovar) |
| [`benchmarks`](https://github.com/kovar-run/benchmarks) | Programs that are measured, in every language, and what was measured | [`kovar`](https://github.com/kovar-run/kovar) |
| [`examples`](https://github.com/kovar-run/examples) | Whole programs for people to read and run, from one page to reference applications | [`kovar`](https://github.com/kovar-run/kovar), [`spec`](https://github.com/kovar-run/spec) |
| [`editors`](https://github.com/kovar-run/editors) | Everything that an editor needs, except the language server | [`spec`](https://github.com/kovar-run/spec), [`conformance`](https://github.com/kovar-run/conformance), [`kovar`](https://github.com/kovar-run/kovar), [`brand`](https://github.com/kovar-run/brand) |
| [`book`](https://github.com/kovar-run/book) | Learn Kovar, the frameworks book and the reference, as pages and PDFs | [`spec`](https://github.com/kovar-run/spec), [`std`](https://github.com/kovar-run/std), [`batteries`](https://github.com/kovar-run/batteries), [`verification`](https://github.com/kovar-run/verification), [`conformance`](https://github.com/kovar-run/conformance), [`kovar`](https://github.com/kovar-run/kovar), [`brand`](https://github.com/kovar-run/brand) |
| [`website`](https://github.com/kovar-run/website) | The website kovar.run | [`book`](https://github.com/kovar-run/book), [`brand`](https://github.com/kovar-run/brand), [`spec`](https://github.com/kovar-run/spec), [`verification`](https://github.com/kovar-run/verification), [`std`](https://github.com/kovar-run/std), [`batteries`](https://github.com/kovar-run/batteries), [`conformance`](https://github.com/kovar-run/conformance) |
| [`brand`](https://github.com/kovar-run/brand) | Logo, colours, drawings and the brand book | none |
| [`.github`](https://github.com/kovar-run/.github) | The front page of the organisation, the policies, and the shared files of all repositories | none |

<!-- /repositories -->

Start with [Learn Kovar](https://github.com/kovar-run/book), the [specification](https://github.com/kovar-run/spec) and the [build plan](https://github.com/kovar-run/kovar/tree/main/plan).

<sub>Code: MIT OR Apache-2.0 · Spec and books: CC BY 4.0 · Contributions by DCO sign-off · Website: kovar.run</sub>
