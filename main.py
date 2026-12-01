from pathlib import Path

from sub_agents import generate_cad_for_infer

INPUT_PROMPT = (
    "Make me a cycloidal drive for a 6V DC motor that provides a 100:1 "
    "gear reduction, which I will 3D print."
)


def main() -> None:
    """Run the full AgentCAD pipeline: infer -> research -> split -> CAD."""
    print(f"Input prompt: {INPUT_PROMPT}\n")

    result = generate_cad_for_infer(
        INPUT_PROMPT,
        auto_approve=True,
        backend="g4f",          # inference / research / parts -> g4f (gpt)
        cad_backend="opencode", # CAD code generation -> opencode
        parallel=True,          # generate parts concurrently via thread pool
        max_workers=4,
    )

    print("=" * 60)
    print("PIPELINE COMPLETE")
    print("=" * 60)
    print(f"\nInference (main subject):\n  {result['inference']}")
    print(f"\nResearch document length: {len(result['research'])} chars")
    print(f"\nParts ({len(result['parts'])}):")
    for i, part in enumerate(result["parts"], start=1):
        print(f"  {i}. {part}")
    print(f"\nCAD files generated ({len(result['cad_files'])}):")
    for path in result["cad_files"]:
        print(f"  {path}")

    research_path = Path("research_doc.txt")
    print(f"\nResearch document saved to: {research_path.resolve()}")
    print(f"CAD output directory: {Path('cad').resolve()}")


if __name__ == "__main__":
    main()
