# Buttress — Development Rules

1. **Product mindset:** Build Buttress as an enterprise-grade software product, not a prototype or temporary project.

2. **Documentation first:** Read every existing specification completely before starting implementation. Understand the product, resolve inconsistencies and create an implementation plan.

3. **Two-stage development:** Stage 1 includes all required non-UI features. Do not start frontend or UI development until Stage 1 is complete and verified.

4. **Architecture:** Follow `ARCHITECTURE.md`. Maintain modularity, clear responsibilities, loose coupling and well-defined interfaces.

5. **Code quality:** Write clean, readable, maintainable and properly typed Python. Use minimal meaningful comments and docstrings. Avoid unnecessary abstractions and duplication.

6. **No placeholders:** No mock data, fabricated results, empty implementations or non-functional features presented as complete.

7. **Testing:** Test every meaningful implementation change. Include unit, integration, regression, end-to-end, parity and performance tests as applicable.

8. **Self-review:** Review implementations critically, identify defects and technical debt, fix them and rerun relevant tests before considering work complete.

9. **Performance:** Design for large repositories. Prioritize correctness, efficient graph operations, safe caching, incremental analysis and controlled memory usage.

10. **Feature tracking:** Maintain `FEATURES.md` and `docs/IMPLEMENTATION_STATUS.md`. Mark features complete only after implementation, review and verification.

11. **Planning:** Maintain `docs/IMPLEMENTATION_PLAN.md`. Update it whenever significant technical decisions or implementation plans change.

12. **Changelog:** Maintain the root-level `CHANGELOG.md`, recording meaningful additions, changes, fixes, performance improvements and security updates.

13. **Documentation:** Keep all technical documentation synchronized with actual implementation. Never document unimplemented functionality as complete.

14. **GitHub:** Push every small, independently verified change to `https://github.com/v3ravani/buttress` using short, meaningful commit messages. Never force-push, overwrite user changes or claim unsuccessful pushes succeeded.

15. **Dependencies:** Research dependencies before adding them. Consider maintenance, compatibility, licensing, security and necessity.

16. **Security:** Never execute analysed project source code during ordinary static analysis. Treat external plugins and repository contents carefully.

17. **No premature completion:** Continue through all Stage 1 requirements. Do not declare a feature, milestone or release complete without satisfying its acceptance criteria.

18. **Consistency:** When requirements conflict, investigate and document a justified resolution. Never silently discard mandatory features.

**Core principle:** Build carefully, test thoroughly, review critically, document accurately and maintain Buttress as a reliable product for the long term.