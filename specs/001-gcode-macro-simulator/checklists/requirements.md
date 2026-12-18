# Specification Quality Checklist: Mô phỏng G-code Macro A

**Purpose**: Validate specification completeness and quality before proceeding to planning
**Created**: 2026-11-10
**Feature**: [spec.md](../spec.md)

## Content Quality

- [x] No implementation details (languages, frameworks, APIs)
- [x] Focused on user value and business needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No [NEEDS CLARIFICATION] markers remain
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are technology-agnostic (no implementation details)
- [x] All acceptance scenarios are defined
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] All functional requirements have clear acceptance criteria
- [x] User scenarios cover primary flows
- [x] Feature meets measurable outcomes defined in Success Criteria
- [x] No implementation details leak into specification

## Notes

- Review 2026-11-10: 16/16 passed. Domain rules define expected behavior without selecting software technologies.
- Review 2026-11-12: 16/16 passed after adding automatic Variable Watch discovery. The spec now defines eligible variable sources, de-duplication, update timing, failed assignments, read-only access, and Clear behavior.
- Review 2026-11-15: 16/16 passed for the planned X/Y/Z oscillation extension. Story 5 defines checkbox behavior without NC, absolute ?200 mm stops, speed, and phase-preserving toggle behavior, time/geometry combination with NC, system-variable position, state transitions, edge cases, measurable outcomes, and explicit defaults. Implementation remains pending in tasks T050–T062.
- Scope: Macro A, program selection/calls, variables and toolpath. Pattern Data Input declarations are interpreted as metadata; no separate pattern-entry UI is added.
- B-64304EN/02 chapter 18 resolves H90–H93 and #5900. CNC pattern UI and PLC/external signal emulation remain outside the app scope.
- source-notes contains independently calculated expectations, not runtime simulation results.
- No extensions.yml exists: before_specify and after_specify hooks absent. Constitution remains a template.
