"""
COGNITARA rich, topic-specific learning-approach content.

Rule-based, deterministic, no ML, no invented facts. All content derives from
the topic registry in engine.py. Each topic has content for all three
approaches:

  * visual     -> diagrams, analogies, visual explanations, key takeaways
  * stepbystep -> what/why/how, terminology, steps, syntax, common mistakes
  * dryrun     -> code execution tracing, variable/memory state, trace tables

Structure: LEARNING_CONTENT[topic_key][approach_key][concept_key] -> content dict.

Approach keys match engine.LEARNING_APPROACH_KEYS: "concept", "example", "practice".
Concept keys match the concept keys in engine.py topic registries.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Helper builders for consistent content shapes
# ---------------------------------------------------------------------------

def _check(question, options, answer, explanation):
    return {
        "question": question,
        "options": options,
        "answer": answer,
        "explanation": explanation,
    }


# ===========================================================================
# TOPIC: recursion
# ===========================================================================

RECURSION_VISUAL = {
    "fundamentals": {
        "title": "The Recursive Call Tree",
        "objective": "See how one recursive call branches into smaller copies of itself until a base case is reached.",
        "diagram_type": "call_tree",
        "visual_description": (
            "factorial(4) is drawn as the root. Arrows point downward to factorial(3), "
            "factorial(2), factorial(1), and factorial(0) — each level smaller than the one above. "
            "The base case factorial(0) = 1 sits at the bottom with no outgoing arrows."
        ),
        "analogy": (
            "Like a set of Russian nesting dolls: each doll holds a smaller doll inside, "
            "until the tiniest doll (the base case) has nothing inside it."
        ),
        "worked_example": (
            "factorial(4) → 4 × factorial(3) → 4 × 3 × factorial(2) → 4 × 3 × 2 × factorial(1) → "
            "4 × 3 × 2 × 1 × factorial(0) → 4 × 3 × 2 × 1 × 1 = 24."
        ),
        "key_takeaways": [
            "Each recursive call works on a smaller input.",
            "The call tree grows downward until it reaches the base case.",
            "Without a base case, the tree never stops growing.",
        ],
        "understanding_check": _check(
            "In the call tree for factorial(3), which call sits at the bottom (the base case)?",
            ["factorial(3)", "factorial(2)", "factorial(1)", "factorial(0)"],
            "D",
            "factorial(0) = 1 is the base case — it stops the recursion and is the last call reached.",
        ),
    },
    "base_case": {
        "title": "The Base Case — the Stopping Point",
        "objective": "Identify the condition that ends recursion and prevents infinite calls.",
        "diagram_type": "stop_condition",
        "visual_description": (
            "A flowchart shows two paths: one continues recursing (arrow loops back), "
            "and the other reaches the base case (arrow terminates with a stop symbol). "
            "The base case is drawn as a solid end node with no outgoing arrow."
        ),
        "analogy": (
            "Like a staircase: you keep going down steps (recursive calls) until you reach "
            "the ground floor (base case), where you stop."
        ),
        "worked_example": (
            "countdown(3): print 3 → countdown(2) → print 2 → countdown(1) → print 1 → "
            "countdown(0) → n <= 0 is true → print 'Done' → return (stop)."
        ),
        "key_takeaways": [
            "The base case answers the simplest input directly, with no recursive call.",
            "Every chain of recursive calls must reach a base case.",
            "Missing or unreachable base case → stack overflow.",
        ],
        "understanding_check": _check(
            "What happens if a recursive function has no reachable base case?",
            ["It returns zero immediately", "It may recurse until a stack overflow",
             "It becomes a loop automatically", "It creates a new function"],
            "B",
            "Without a reachable stopping condition, calls keep piling up on the call stack until it overflows.",
        ),
    },
    "tracing": {
        "title": "Tracing the Call-and-Return Sequence",
        "objective": "Follow the order of calls and see how return values travel back up.",
        "diagram_type": "trace_flow",
        "visual_description": (
            "Two-way arrows: solid arrows point down (calls descending toward base case), "
            "dashed arrows point up (returns unwinding back to the original caller). "
            "Each level shows its call and its returned value side by side."
        ),
        "analogy": (
            "Like sending a messenger down a chain of assistants: each passes the task down "
            "until the last one answers, then answers travel back up the same chain."
        ),
        "worked_example": (
            "factorial(3): calls go 3 → 2 → 1 → 0. Returns go 1 → 1 → 2 → 6. "
            "factorial(0) returns 1 first; factorial(1) returns 1×1=1; factorial(2) returns 2×1=2; "
            "factorial(3) returns 3×2=6."
        ),
        "key_takeaways": [
            "Calls descend toward the base case first.",
            "Returns unwind from the base case back to the original caller.",
            "Each level multiplies its input by the value returned from below.",
        ],
        "understanding_check": _check(
            "If factorial(3) = 3 × factorial(2), what is the next call?",
            ["factorial(3)", "factorial(2)", "factorial(1)", "factorial(0)"],
            "B",
            "The recursive step calls the same function with a smaller input: factorial(2).",
        ),
    },
    "call_stack": {
        "title": "The Call Stack — Waiting Frames",
        "objective": "Visualize how waiting calls stay active in memory until they return.",
        "diagram_type": "stack_frames",
        "visual_description": (
            "Stack frames drawn as stacked boxes. factorial(3) is at the bottom, then "
            "factorial(2), factorial(1), factorial(0) on top. factorial(0) is popped first "
            "when it returns, then factorial(1), factorial(2), factorial(3)."
        ),
        "analogy": (
            "Like a stack of trays in a cafeteria: the last tray placed on top is the first "
            "one taken off. Each recursive call pushes a new frame; each return pops one off."
        ),
        "worked_example": (
            "factorial(3) pushes frame 3, which waits. Pushes frame 2, waits. Pushes frame 1, "
            "waits. Pushes frame 0 (base case) → returns 1 → pop frame 0. Frame 1 gets 1, "
            "returns 1×1=1 → pop. Frame 2 gets 1, returns 2×1=2 → pop. Frame 3 gets 2, "
            "returns 3×2=6 → pop."
        ),
        "key_takeaways": [
            "Each call creates a stack frame with local variables and a return point.",
            "The deepest call (base case) returns first; its frame pops first.",
            "Control resumes in the frame below after a pop.",
        ],
        "understanding_check": _check(
            "In factorial(3), which call reaches the base case first?",
            ["factorial(3)", "factorial(2)", "factorial(1)", "factorial(0)"],
            "D",
            "Calls descend 3 → 2 → 1 → 0, so factorial(0) reaches the base case first.",
        ),
    },
}

RECURSION_STEPBYSTEP = {
    "fundamentals": {
        "title": "Recursion Fundamentals",
        "what_is": (
            "Recursion is a programming technique where a function calls itself to solve a "
            "smaller version of the same problem. Each call works on a reduced input until "
            "the problem is simple enough to answer directly."
        ),
        "why_needed": (
            "Some problems are naturally defined in terms of themselves — factorial, "
            "Fibonacci, tree traversal, divide-and-conquer. Recursion lets you express these "
            "solutions cleanly without writing nested loops by hand."
        ),
        "how_it_works": (
            "1. Check if the input matches the base case. 2. If yes, return the direct answer. "
            "3. If no, call the same function with a smaller input. 4. Combine the result with "
            "the current input to produce the final answer."
        ),
        "terminology": ["self-call", "subproblem", "recursive step", "base case"],
        "steps": [
            "Identify the base case (simplest input, direct answer).",
            "Identify the recursive step (call self with smaller input).",
            "Ensure every recursive call moves closer to the base case.",
            "Combine results as the calls unwind.",
        ],
        "syntax_or_algorithm": (
            "def factorial(n):\n"
            "    if n == 0:          # base case\n"
            "        return 1\n"
            "    return n * factorial(n - 1)  # recursive step"
        ),
        "worked_example": "factorial(4) = 4 × 3 × 2 × 1 × 1 = 24.",
        "common_mistakes": [
            "Forgetting the base case → infinite recursion / stack overflow.",
            "Recursive call not reducing the input → never reaches base case.",
            "Not returning the recursive result → answer is lost.",
        ],
        "complexity": "Time O(n) for n recursive calls; Space O(n) for the call stack.",
        "knowledge_check": [
            _check(
                "What are the two required parts of a recursive function?",
                ["A loop and a variable", "A base case and a recursive step",
                 "A class and an object", "A file and a database"],
                "B",
                "A recursive function needs a stopping condition (base case) and a self-call on smaller input.",
            ),
        ],
    },
    "base_case": {
        "title": "Base Case Understanding",
        "what_is": (
            "The base case is the simplest instance of a recursive problem — the input small "
            "enough to answer without making another recursive call. It is the stopping condition."
        ),
        "why_needed": (
            "Without a base case, recursion never stops. Every call spawns another call, and "
            "the call stack grows until the program crashes with a stack overflow."
        ),
        "how_it_works": (
            "1. At the start of the function, check if input matches the base case. 2. If yes, "
            "return the known answer. 3. If no, proceed with the recursive step. 4. Every "
            "possible chain of calls must eventually reach a base case."
        ),
        "terminology": ["stopping condition", "termination", "stack overflow"],
        "steps": [
            "Ask: what is the smallest possible input?",
            "Decide what answer to return for that input.",
            "Write it as an if-statement at the top of the function.",
            "Verify every recursive path eventually hits it.",
        ],
        "syntax_or_algorithm": (
            "def countdown(n):\n"
            "    if n <= 0:      # reachable base case\n"
            "        print('Done')\n"
            "        return\n"
            "    print(n)\n"
            "    countdown(n - 1)"
        ),
        "worked_example": "factorial base case: factorial(0) = 1; countdown base case: n <= 0.",
        "common_mistakes": [
            "Base case that can never be reached (e.g., n == 5 when counting down from 3).",
            "Base case placed after the recursive call (unreachable).",
            "Confusing the base case with the recursive step.",
        ],
        "complexity": "The base case runs in O(1); it prevents unbounded O(n) stack growth.",
        "knowledge_check": [
            _check(
                "Why is a base case necessary in recursion?",
                ["To increase memory usage", "To stop recursive calls and prevent overflow",
                 "To create more functions", "To repeat forever"],
                "B",
                "The base case provides the stopping condition so recursion terminates.",
            ),
        ],
    },
    "tracing": {
        "title": "Recursive Call Tracing",
        "what_is": (
            "Tracing means writing down each recursive call and its result in order. Calls "
            "descend toward the base case; results travel back up (unwinding) to produce the "
            "final answer."
        ),
        "why_needed": (
            "Tracing lets you verify a recursive function works correctly by hand, catch "
            "off-by-one errors, and understand how return values propagate through nested calls."
        ),
        "how_it_works": (
            "1. Write the initial call. 2. Expand each recursive call one line at a time. "
            "3. Stop expanding at the base case. 4. Substitute return values back up from the "
            "base case to the original call."
        ),
        "terminology": ["dry run", "return value", "unwinding"],
        "steps": [
            "Write the first call (e.g., factorial(3)).",
            "Expand: 3 × factorial(2), then 3 × (2 × factorial(1)), etc.",
            "Reach the base case: factorial(0) = 1.",
            "Unwind: substitute values back up: 1, 2, 6.",
        ],
        "syntax_or_algorithm": (
            "factorial(3)\n= 3 * factorial(2)\n= 3 * (2 * factorial(1))\n"
            "= 3 * (2 * (1 * factorial(0)))\n= 3 * (2 * (1 * 1)) = 6"
        ),
        "worked_example": "factorial(3): calls 3→2→1→0, returns 1→1→2→6.",
        "common_mistakes": [
            "Skipping intermediate calls in the trace.",
            "Starting unwinding from the wrong level.",
            "Forgetting to carry each returned value to the caller.",
        ],
        "complexity": "Trace length is O(n) lines for n nested calls.",
        "knowledge_check": [
            _check(
                "What does 'unwinding' mean in recursion?",
                ["Calls going deeper", "Return values travelling back up",
                 "Deleting stack frames", "Sorting results"],
                "B",
                "Unwinding is the phase where return values propagate from the base case back to the original caller.",
            ),
        ],
    },
    "call_stack": {
        "title": "Call Stack Understanding",
        "what_is": (
            "The call stack is memory that tracks active function calls. Each recursive call "
            "creates a new stack frame with local variables and the point where execution "
            "paused. Frames are pushed on call and popped on return."
        ),
        "why_needed": (
            "Understanding the stack explains why recursion uses memory proportional to call "
            "depth, why deep recursion can overflow, and why local variables in different "
            "calls don't interfere with each other."
        ),
        "how_it_works": (
            "1. A call pushes a new frame on top of the stack. 2. That frame waits while the "
            "recursive call executes. 3. When the recursive call returns, its frame pops. "
            "4. Control resumes in the waiting frame below."
        ),
        "terminology": ["stack frame", "push", "pop", "memory"],
        "steps": [
            "Push a frame for the initial call.",
            "Push a frame for each recursive call.",
            "Pop the base-case frame first when it returns.",
            "Pop remaining frames in reverse order as values return.",
        ],
        "syntax_or_algorithm": (
            "factorial(3)  -> waits for factorial(2)\n"
            "  factorial(2) -> waits for factorial(1)\n"
            "    factorial(1) -> waits for factorial(0)\n"
            "      factorial(0) -> returns 1   (first pop)"
        ),
        "worked_example": "factorial(3): frames pushed 3,2,1,0; popped 0,1,2,3.",
        "common_mistakes": [
            "Thinking all calls execute at the same time (they wait in order).",
            "Forgetting that a paused call keeps its local variables.",
            "Assuming the last call returns last (it returns first).",
        ],
        "complexity": "Space O(n) for n nested frames; time O(n) for n calls plus returns.",
        "knowledge_check": [
            _check(
                "When is a recursive call removed from the call stack?",
                ["Only after restarting", "When the computer starts",
                 "Before execution", "When that function call returns"],
                "D",
                "A frame is popped when its function call returns a value.",
            ),
        ],
    },
}

RECURSION_DRYRUN = {
    "fundamentals": {
        "title": "Dry Run: Tracing factorial(4)",
        "code_example": "def factorial(n):\n    if n == 0:\n        return 1\n    return n * factorial(n - 1)",
        "initial_state": "n = 4; no stack frames yet; result unknown.",
        "execution_steps": [
            "Call factorial(4): n=4, not base case, will call factorial(3).",
            "Call factorial(3): n=3, not base case, will call factorial(2).",
            "Call factorial(2): n=2, not base case, will call factorial(1).",
            "Call factorial(1): n=1, not base case, will call factorial(0).",
            "Call factorial(0): n=0, base case → return 1.",
            "factorial(1) returns 1 * 1 = 1.",
            "factorial(2) returns 2 * 1 = 2.",
            "factorial(3) returns 3 * 2 = 6.",
            "factorial(4) returns 4 * 6 = 24.",
        ],
        "variable_changes": [
            {"step": "factorial(4)", "variable": "n", "before": "4", "after": "4"},
            {"step": "factorial(3)", "variable": "n", "before": "3", "after": "3"},
            {"step": "factorial(0)", "variable": "return value", "before": "—", "after": "1"},
            {"step": "factorial(4)", "variable": "final result", "before": "unknown", "after": "24"},
        ],
        "intermediate_outputs": ["factorial(0) → 1", "factorial(1) → 1", "factorial(2) → 2",
                                "factorial(3) → 6", "factorial(4) → 24"],
        "final_output": "24",
        "trace_table": [
            {"step": 1, "line": "call factorial(4)", "variables": "n=4", "output": "—"},
            {"step": 2, "line": "call factorial(3)", "variables": "n=3", "output": "—"},
            {"step": 3, "line": "call factorial(2)", "variables": "n=2", "output": "—"},
            {"step": 4, "line": "call factorial(1)", "variables": "n=1", "output": "—"},
            {"step": 5, "line": "call factorial(0) → base case", "variables": "n=0", "output": "return 1"},
            {"step": 6, "line": "factorial(1) returns", "variables": "n=1, result=1", "output": "1"},
            {"step": 7, "line": "factorial(2) returns", "variables": "n=2, result=2", "output": "2"},
            {"step": 8, "line": "factorial(3) returns", "variables": "n=3, result=6", "output": "6"},
            {"step": 9, "line": "factorial(4) returns", "variables": "n=4, result=24", "output": "24"},
        ],
        "predict_next": _check(
            "After factorial(1) returns 1, what does factorial(2) return?",
            ["1", "2", "3", "4"],
            "B",
            "factorial(2) = 2 × factorial(1) = 2 × 1 = 2.",
        ),
        "practice_challenge": {
            "code": "def sum_down(n):\n    if n == 0:\n        return 0\n    return n + sum_down(n - 1)\n\nresult = sum_down(3)",
            "solution": "6",
            "explanation": "sum_down(3) = 3 + sum_down(2) = 3 + 2 + sum_down(1) = 3 + 2 + 1 + sum_down(0) = 3 + 2 + 1 + 0 = 6.",
        },
    },
    "base_case": {
        "title": "Dry Run: Countdown Base Case",
        "code_example": "def countdown(n):\n    if n <= 0:\n        print('Done')\n        return\n    print(n)\n    countdown(n - 1)",
        "initial_state": "n = 3; output empty; call stack empty.",
        "execution_steps": [
            "countdown(3): n=3, not <= 0, print 3, call countdown(2).",
            "countdown(2): n=2, not <= 0, print 2, call countdown(1).",
            "countdown(1): n=1, not <= 0, print 1, call countdown(0).",
            "countdown(0): n=0, n <= 0 is true → print 'Done', return.",
        ],
        "variable_changes": [
            {"step": "countdown(3)", "variable": "n", "before": "3", "after": "3"},
            {"step": "countdown(0)", "variable": "condition n<=0", "before": "false", "after": "true"},
            {"step": "countdown(0)", "variable": "action", "before": "recurse", "after": "print Done + return"},
        ],
        "intermediate_outputs": ["3", "2", "1", "Done"],
        "final_output": "3\n2\n1\nDone",
        "trace_table": [
            {"step": 1, "line": "countdown(3)", "variables": "n=3", "output": "print 3"},
            {"step": 2, "line": "countdown(2)", "variables": "n=2", "output": "print 2"},
            {"step": 3, "line": "countdown(1)", "variables": "n=1", "output": "print 1"},
            {"step": 4, "line": "countdown(0) → base case", "variables": "n=0", "output": "print Done, return"},
        ],
        "predict_next": _check(
            "After printing 1, what does countdown do next?",
            ["Print 0", "Call countdown(0)", "Stop immediately", "Print 'Done' only"],
            "B",
            "Since n=1 is not <= 0, it prints 1 then calls countdown(0).",
        ),
        "practice_challenge": {
            "code": "def countdown(n):\n    if n <= 0:\n        return\n    print(n)\n    countdown(n - 1)\n\ncountdown(2)",
            "solution": "2\n1",
            "explanation": "countdown(2) prints 2, calls countdown(1) which prints 1, calls countdown(0) which returns without printing.",
        },
    },
    "tracing": {
        "title": "Dry Run: Tracing factorial(3) Step by Step",
        "code_example": "def factorial(n):\n    if n == 0:\n        return 1\n    return n * factorial(n - 1)\n\nprint(factorial(3))",
        "initial_state": "Call factorial(3); no return values yet.",
        "execution_steps": [
            "factorial(3): n=3 ≠ 0, compute 3 * factorial(2), wait.",
            "factorial(2): n=2 ≠ 0, compute 2 * factorial(1), wait.",
            "factorial(1): n=1 ≠ 0, compute 1 * factorial(0), wait.",
            "factorial(0): n=0 → base case → return 1.",
            "factorial(1): receives 1, returns 1 * 1 = 1.",
            "factorial(2): receives 1, returns 2 * 1 = 2.",
            "factorial(3): receives 2, returns 3 * 2 = 6.",
            "print(6) → output: 6.",
        ],
        "variable_changes": [
            {"step": "factorial(3)", "variable": "pending multiplication", "before": "3 × ?", "after": "3 × 2"},
            {"step": "factorial(2)", "variable": "pending multiplication", "before": "2 × ?", "after": "2 × 1"},
            {"step": "factorial(0)", "variable": "return value", "before": "—", "after": "1"},
        ],
        "intermediate_outputs": ["factorial(0) → 1", "factorial(1) → 1", "factorial(2) → 2",
                                "factorial(3) → 6"],
        "final_output": "6",
        "trace_table": [
            {"step": 1, "line": "factorial(3) → 3 * factorial(2)", "variables": "n=3", "output": "waiting"},
            {"step": 2, "line": "factorial(2) → 2 * factorial(1)", "variables": "n=2", "output": "waiting"},
            {"step": 3, "line": "factorial(1) → 1 * factorial(0)", "variables": "n=1", "output": "waiting"},
            {"step": 4, "line": "factorial(0) → base case", "variables": "n=0", "output": "return 1"},
            {"step": 5, "line": "factorial(1) → 1 * 1", "variables": "n=1", "output": "return 1"},
            {"step": 6, "line": "factorial(2) → 2 * 1", "variables": "n=2", "output": "return 2"},
            {"step": 7, "line": "factorial(3) → 3 * 2", "variables": "n=3", "output": "return 6"},
        ],
        "predict_next": _check(
            "After factorial(0) returns 1, what is the next return value computed?",
            ["1", "2", "3", "6"],
            "A",
            "factorial(1) computes 1 * factorial(0) = 1 * 1 = 1.",
        ),
        "practice_challenge": {
            "code": "def product(n):\n    if n == 1:\n        return 1\n    return n * product(n - 1)\n\nprint(product(4))",
            "solution": "24",
            "explanation": "product(4) = 4 × product(3) = 4 × 3 × product(2) = 4 × 3 × 2 × product(1) = 4 × 3 × 2 × 1 = 24.",
        },
    },
    "call_stack": {
        "title": "Dry Run: Call Stack for factorial(3)",
        "code_example": "def factorial(n):\n    if n == 0:\n        return 1\n    return n * factorial(n - 1)",
        "initial_state": "Empty call stack; about to call factorial(3).",
        "execution_steps": [
            "Push frame for factorial(3): n=3, waiting for factorial(2).",
            "Push frame for factorial(2): n=2, waiting for factorial(1).",
            "Push frame for factorial(1): n=1, waiting for factorial(0).",
            "Push frame for factorial(0): n=0, base case → returns 1.",
            "Pop frame factorial(0). Resume factorial(1): 1 × 1 = 1.",
            "Pop frame factorial(1). Resume factorial(2): 2 × 1 = 2.",
            "Pop frame factorial(2). Resume factorial(3): 3 × 2 = 6.",
            "Pop frame factorial(3): final result 6.",
        ],
        "variable_changes": [
            {"step": "factorial(3)", "variable": "stack depth", "before": "0", "after": "1"},
            {"step": "factorial(0)", "variable": "stack depth", "before": "3", "after": "4"},
            {"step": "after return", "variable": "stack depth", "before": "4", "after": "0"},
        ],
        "intermediate_outputs": ["frames: [3]", "frames: [3,2]", "frames: [3,2,1]",
                                "frames: [3,2,1,0]", "frames: [3,2,1]", "frames: [3,2]",
                                "frames: [3]", "frames: []"],
        "final_output": "6",
        "trace_table": [
            {"step": 1, "line": "push factorial(3)", "variables": "stack=[3]", "output": "n=3 waiting"},
            {"step": 2, "line": "push factorial(2)", "variables": "stack=[3,2]", "output": "n=2 waiting"},
            {"step": 3, "line": "push factorial(1)", "variables": "stack=[3,2,1]", "output": "n=1 waiting"},
            {"step": 4, "line": "push factorial(0)", "variables": "stack=[3,2,1,0]", "output": "base case return 1"},
            {"step": 5, "line": "pop factorial(0)", "variables": "stack=[3,2,1]", "output": "factorial(1) resumes"},
            {"step": 6, "line": "pop factorial(1)", "variables": "stack=[3,2]", "output": "factorial(2) resumes"},
            {"step": 7, "line": "pop factorial(2)", "variables": "stack=[3]", "output": "factorial(3) resumes"},
            {"step": 8, "line": "pop factorial(3)", "variables": "stack=[]", "output": "final result 6"},
        ],
        "predict_next": _check(
            "After factorial(0) is pushed (4th frame), what happens next?",
            ["factorial(3) returns", "factorial(0) returns and pops",
             "factorial(1) is pushed again", "stack clears"],
            "B",
            "The base case factorial(0) returns 1 immediately, then its frame pops.",
        ),
        "practice_challenge": {
            "code": "def count_calls(n):\n    if n <= 0:\n        return 0\n    return 1 + count_calls(n - 1)\n\nprint(count_calls(3))",
            "solution": "3",
            "explanation": "4 frames pushed (3,2,1,0). Each returns: 0, then 1+0=1, then 1+1=2, then 1+2=3.",
        },
    },
}

# ===========================================================================
# TOPIC: arrays
# ===========================================================================

ARRAYS_VISUAL = {
    "arr_fundamentals": {
        "title": "Array as an Ordered Row of Boxes",
        "objective": "Visualize an array as numbered slots, each holding one value, in fixed order.",
        "diagram_type": "array_slots",
        "visual_description": (
            "Five boxes drawn side by side, numbered 0 to 4 above them. Each box contains a "
            "value (e.g., [10, 20, 30, 40, 50]). Arrows point from each index number to its box."
        ),
        "analogy": (
            "Like a row of mailboxes at an apartment building: each mailbox has a fixed number, "
            "and you can go directly to mailbox #2 without opening #0 or #1."
        ),
        "worked_example": "nums = [10, 20, 30, 40]; nums[0] is 10; nums[2] is 30.",
        "key_takeaways": [
            "Each element has a fixed position (index) starting at 0.",
            "Order is preserved — elements stay where placed.",
            "Index access goes straight to a position (no scanning).",
        ],
        "understanding_check": _check(
            "In nums = [10, 20, 30, 40], which index holds the value 30?",
            ["0", "1", "2", "3"],
            "C",
            "Index 0→10, 1→20, 2→30, 3→40, so 30 is at index 2.",
        ),
    },
    "arr_indexing": {
        "title": "Zero-Based Indexing and Negative Indexing",
        "objective": "See how positive indexes count from the start and negative from the end.",
        "diagram_type": "index_line",
        "visual_description": (
            "Array ['a', 'b', 'c'] shown with positive indexes 0,1,2 above and negative "
            "indexes -3,-2,-1 below. Arrows show arr[0]='a' and arr[-1]='c'."
        ),
        "analogy": (
            "Like floors in a building: ground floor is 0, going up is 1,2,3; going down to "
            "the basement is -1 (last), -2 (second to last)."
        ),
        "worked_example": "arr = ['a', 'b', 'c']; arr[0]='a', arr[-1]='c', arr[-2]='b'.",
        "key_takeaways": [
            "Python uses zero-based indexing: first element is index 0.",
            "Negative indexes count backward from the end (-1 is last).",
            "Valid range is 0 to len(arr)-1, or -len(arr) to -1.",
        ],
        "understanding_check": _check(
            "For arr = ['p', 'q', 'r', 's'], which expression returns the last element?",
            ["arr[4]", "arr[-1]", "arr[0]", "arr[-5]"],
            "B",
            "arr[-1] uses negative indexing to get the last element 's'.",
        ),
    },
    "arr_insert_delete": {
        "title": "Insertion and Deletion Shift Elements",
        "objective": "Visualize how elements move when inserting or deleting in the middle.",
        "diagram_type": "shift_elements",
        "visual_description": (
            "Array [1, 2, 4] shown. Insert 3 at index 2: draw 4 shifting right to make room, "
            "then 3 placed at index 2 → [1, 2, 3, 4]. Delete index 1: draw 3 and 4 shifting "
            "left → [1, 3, 4]."
        ),
        "analogy": (
            "Like people standing in a line: if someone new joins in the middle, everyone "
            "behind them steps back one spot. If someone leaves, everyone behind steps forward."
        ),
        "worked_example": "[1, 2, 4] insert(2,3) → [1,2,3,4]; pop(1) → [1,3,4].",
        "key_takeaways": [
            "append() adds to the end; no shifting needed.",
            "insert(i, x) shifts elements at i and beyond to the right.",
            "pop(i) removes element i and shifts later elements left.",
        ],
        "understanding_check": _check(
            "After arr = [1, 2, 4] and arr.insert(2, 3), what is arr?",
            ["[1, 3, 2, 4]", "[3, 1, 2, 4]", "[1, 2, 4, 3]", "[1, 2, 3, 4]"],
            "D",
            "insert(2, 3) places 3 at index 2, shifting 4 right → [1, 2, 3, 4].",
        ),
    },
    "arr_searching": {
        "title": "Linear Search Step by Step",
        "objective": "See how linear search checks each element until the target is found.",
        "diagram_type": "search_scan",
        "visual_description": (
            "Array [3, 7, 2, 9] shown. A cursor moves left to right: checks 3 (not 7), "
            "checks 7 (found!) at index 1. Arrow stops at the match."
        ),
        "analogy": (
            "Like looking through a shelf of books one by one from left to right until you "
            "find the title you want."
        ),
        "worked_example": "Search for 7 in [3, 7, 2]: checks 3, then 7 → returns index 1.",
        "key_takeaways": [
            "Checks elements one by one from the start.",
            "Stops early when the target is found.",
            "Returns -1 if the target is not in the array.",
        ],
        "understanding_check": _check(
            "Using linear search on arr = [5, 8, 2, 9], what index is returned for target 2?",
            ["0", "1", "2", "-1"],
            "D",
            "Checks 5(idx0), 8(idx1), then 2(idx2) → returns 2.",
        ),
    },
    "arr_complexity": {
        "title": "Cost of Array Operations",
        "objective": "Compare O(1) index access vs O(n) scanning or shifting.",
        "diagram_type": "cost_compare",
        "visual_description": (
            "Two diagrams side by side: (1) direct arrow to arr[2] labeled O(1); "
            "(2) cursor scanning every element labeled O(n). Size of array shown growing."
        ),
        "analogy": (
            "O(1) is like knowing your friend's seat number — you go straight there. O(n) is "
            "like asking everyone in the room until you find your friend."
        ),
        "worked_example": "arr[2] is O(1) regardless of array size; looping all elements is O(n).",
        "key_takeaways": [
            "Index access is O(1): constant time, no scanning.",
            "Full traversal, middle insert, middle delete are O(n): grow with array size.",
            "Choose operations based on how cost scales with n.",
        ],
        "understanding_check": _check(
            "What is the time complexity of accessing arr[i] by index?",
            ["O(1)", "O(log n)", "O(n)", "O(n^2)"],
            "A",
            "Index access reads a position directly — constant time O(1).",
        ),
    },
}

ARRAYS_STEPBYSTEP = {
    "arr_fundamentals": {
        "title": "Array Fundamentals",
        "what_is": (
            "An array (Python list) stores an ordered collection of elements. Each element has "
            "a position called an index, starting at 0. Arrays are mutable — you can change, "
            "add, or remove elements after creation."
        ),
        "why_needed": (
            "Arrays are the most common way to store collections of data. They are used when "
            "order matters and you need fast access to elements by position."
        ),
        "how_it_works": (
            "1. Create a list with square brackets: [10, 20, 30]. 2. Access by index: "
            "arr[0] gives 10. 3. Update by index: arr[1] = 99 changes the second element. "
            "4. Iterate with a for loop to visit every element."
        ),
        "terminology": ["ordered collection", "element", "index", "mutable"],
        "steps": [
            "Create a list of values.",
            "Read an element by its index.",
            "Change an element by assigning to its index.",
            "Loop through all elements.",
        ],
        "syntax_or_algorithm": (
            "nums = [10, 20, 30, 40]\nprint(nums[0])   # 10\nnums[2] = 35\nprint(nums)      # [10, 20, 35, 40]"
        ),
        "worked_example": "[10, 20, 30, 40]; nums[0]=10, nums[2]=35 → [10, 20, 35, 40].",
        "common_mistakes": [
            "Using index 1 for the first element (it's index 0).",
            "Accessing an index beyond the list length → IndexError.",
            "Forgetting that lists are 0-indexed.",
        ],
        "complexity": "Access by index: O(1); traversal: O(n).",
        "knowledge_check": [
            _check(
                "What is the index of the first element in a Python list?",
                ["0", "1", "-1", "None of these"],
                "A",
                "Python uses zero-based indexing, so the first element is at index 0.",
            ),
        ],
    },
    "arr_indexing": {
        "title": "Indexing and Traversal",
        "what_is": (
            "Indexing means accessing an element by its position. Python uses zero-based "
            "indexing, so index 0 is the first element and index len(arr)-1 is the last. "
            "Negative indexes count from the end: -1 is the last element."
        ),
        "why_needed": (
            "You need indexing to read or change specific elements, and traversal to process "
            "every element in a collection (e.g., summing all values, finding the maximum)."
        ),
        "how_it_works": (
            "1. Positive index i accesses arr[i] from the start. 2. Negative index -i accesses "
            "from the end (-1 is last). 3. Traversal visits each element in order, usually "
            "with for x in arr or for i in range(len(arr))."
        ),
        "terminology": ["zero-based index", "negative index", "iteration", "bounds"],
        "steps": [
            "Identify valid index range: 0 to len(arr)-1.",
            "Access arr[i] to read element i.",
            "Use arr[-1] for the last element.",
            "Loop with for x in arr to traverse.",
        ],
        "syntax_or_algorithm": (
            "arr = ['a', 'b', 'c']\nfor i in range(len(arr)):\n    print(i, arr[i])"
        ),
        "worked_example": "['a', 'b', 'c']: arr[-1]='c'; loop prints 0 a, 1 b, 2 c.",
        "common_mistakes": [
            "Using arr[len(arr)] → IndexError (out of bounds).",
            "Confusing arr[-1] with the first element.",
            "Going past the end in a loop.",
        ],
        "complexity": "Single access: O(1); full traversal: O(n).",
        "knowledge_check": [
            _check(
                "For arr = ['p', 'q', 'r', 's'], which returns the last element?",
                ["arr[4]", "arr[-1]", "arr[0]", "arr[-5]"],
                "B",
                "arr[-1] uses negative indexing for the last element.",
            ),
        ],
    },
    "arr_insert_delete": {
        "title": "Insertion and Deletion",
        "what_is": (
            "Insertion adds a new element to an array; deletion removes one. In the middle of "
            "an array, these operations shift other elements to maintain order."
        ),
        "why_needed": (
            "Real data changes — you add new items and remove old ones. Understanding how "
            "elements shift helps you predict array contents after each operation."
        ),
        "how_it_works": (
            "1. append(x) adds x to the end (O(1)). 2. insert(i, x) places x at index i, "
            "shifting elements at i and beyond right (O(n)). 3. pop(i) removes element at i, "
            "shifting later elements left (O(n))."
        ),
        "terminology": ["append", "insert", "pop", "shift"],
        "steps": [
            "Use append() to add at the end.",
            "Use insert(i, x) to add at position i.",
            "Use pop(i) to remove position i.",
            "Expect shifting for middle operations.",
        ],
        "syntax_or_algorithm": (
            "arr = [1, 2, 4]\narr.insert(2, 3)  # [1, 2, 3, 4]\narr.pop(1)        # [1, 3, 4]"
        ),
        "worked_example": "[1, 2, 4] insert(2,3) → [1,2,3,4]; pop(1) → [1,3,4].",
        "common_mistakes": [
            "Forgetting that insert shifts later elements right.",
            "Forgetting that pop shifts later elements left.",
            "Using pop() without an index removes the last element.",
        ],
        "complexity": "append/pop end: O(1); insert/pop middle: O(n) due to shifting.",
        "knowledge_check": [
            _check(
                "Why is deleting from the middle of an array costly?",
                ["It makes all values zero", "It requires changing the array name",
                 "Elements after it must be shifted", "Python forbids it"],
                "C",
                "Later elements must move left to fill the gap, taking O(n) time.",
            ),
        ],
    },
    "arr_searching": {
        "title": "Searching",
        "what_is": (
            "Searching checks whether a target value exists in an array and returns its "
            "position. Linear search examines elements one by one from start to end."
        ),
        "why_needed": (
            "You often need to find where a value is stored — e.g., finding a user's record "
            "in a list or checking if an item is in stock."
        ),
        "how_it_works": (
            "1. Start at index 0. 2. Compare each element with the target. 3. If match, return "
            "the index. 4. If end reached without match, return -1."
        ),
        "terminology": ["linear search", "target", "found/not found", "comparison"],
        "steps": [
            "Start at the first element.",
            "Compare with the target.",
            "Return the index if matched.",
            "Return -1 if no match after all elements.",
        ],
        "syntax_or_algorithm": (
            "def linear_search(arr, target):\n    for i, v in enumerate(arr):\n        if v == target:\n            return i\n    return -1"
        ),
        "worked_example": "Search 7 in [3, 7, 2]: checks 3, then 7 → returns index 1.",
        "common_mistakes": [
            "Returning 0 instead of -1 when not found.",
            "Not stopping early when found (wastes time but not incorrect).",
            "Assuming array is sorted (linear search works on unsorted too).",
        ],
        "complexity": "Worst case O(n); best case O(1) if target is first.",
        "knowledge_check": [
            _check(
                "When does linear search stop?",
                ["After checking only the first element", "Only after sorting",
                 "When it finds the target or reaches the end", "After half the array"],
                "C",
                "It stops early on a match, or at the end if not found.",
            ),
        ],
    },
    "arr_complexity": {
        "title": "Time Complexity Basics",
        "what_is": (
            "Time complexity describes how the number of operations grows as input size n "
            "increases. Big-O notation expresses this growth rate."
        ),
        "why_needed": (
            "Knowing complexity helps you choose efficient operations and predict how your "
            "code will slow down as data grows."
        ),
        "how_it_works": (
            "1. Count the basic operations (comparisons, assignments). 2. Express as a function "
            "of n. 3. Keep only the fastest-growing term. 4. Common classes: O(1), O(n), O(n^2)."
        ),
        "terminology": ["Big-O", "O(1)", "O(n)", "input size"],
        "steps": [
            "Identify what n represents (array size).",
            "Count operations in the worst case.",
            "Drop constants and lower-order terms.",
            "Classify as O(1), O(n), or O(n^2).",
        ],
        "syntax_or_algorithm": (
            "arr = [5, 6, 7, 8]\nx = arr[2]      # O(1)\nfor v in arr:    # O(n)\n    print(v)"
        ),
        "worked_example": "Reading arr[2] is O(1); looping all elements is O(n).",
        "common_mistakes": [
            "Thinking O(1) means 'one operation' exactly (it means constant, independent of n).",
            "Assuming all array operations are fast (middle insert/delete are O(n)).",
        ],
        "complexity": "Index access O(1); traversal/search O(n); middle insert/delete O(n).",
        "knowledge_check": [
            _check(
                "Which operation is most likely O(n) for a list of size n?",
                ["Reading arr[0]", "Updating arr[3] = 9", "Getting len(arr)",
                 "Finding a value with linear search"],
                "D",
                "Linear search may compare every element, growing linearly with n.",
            ),
        ],
    },
}

ARRAYS_DRYRUN = {
    "arr_fundamentals": {
        "title": "Dry Run: Array Creation and Access",
        "code_example": "nums = [10, 20, 30, 40]\nprint(nums[0])\nnums[2] = 35\nprint(nums)",
        "initial_state": "nums = [10, 20, 30, 40]; index 0 → 10; index 2 → 30.",
        "execution_steps": [
            "Create list [10, 20, 30, 40] with 4 elements at indexes 0-3.",
            "print(nums[0]): access index 0 → value 10; output 10.",
            "nums[2] = 35: replace element at index 2 (30) with 35.",
            "print(nums): list is now [10, 20, 35, 40].",
        ],
        "variable_changes": [
            {"step": "nums[2] = 35", "variable": "nums[2]", "before": "30", "after": "35"},
            {"step": "final", "variable": "nums", "before": "[10,20,30,40]", "after": "[10,20,35,40]"},
        ],
        "intermediate_outputs": ["10", "[10, 20, 35, 40]"],
        "final_output": "10\n[10, 20, 35, 40]",
        "trace_table": [
            {"step": 1, "line": "nums = [10, 20, 30, 40]", "variables": "nums=[10,20,30,40]", "output": "list created"},
            {"step": 2, "line": "print(nums[0])", "variables": "index 0", "output": "10"},
            {"step": 3, "line": "nums[2] = 35", "variables": "nums[2]=35", "output": "element replaced"},
            {"step": 4, "line": "print(nums)", "variables": "nums=[10,20,35,40]", "output": "[10, 20, 35, 40]"},
        ],
        "predict_next": _check(
            "After nums[2] = 35, what is nums[2]?",
            ["30", "35", "20", "40"],
            "B",
            "Assignment replaced index 2's value with 35.",
        ),
        "practice_challenge": {
            "code": "nums = [5, 6, 7]\nnums[1] = 99\nprint(nums)",
            "solution": "[5, 99, 7]",
            "explanation": "Index 1 (value 6) is replaced by 99, giving [5, 99, 7].",
        },
    },
    "arr_indexing": {
        "title": "Dry Run: Indexing and Negative Index",
        "code_example": "arr = ['a', 'b', 'c']\nprint(arr[0])\nprint(arr[-1])",
        "initial_state": "arr = ['a', 'b', 'c']; length 3; valid indexes 0,1,2 and -3,-2,-1.",
        "execution_steps": [
            "arr[0]: first element → 'a'.",
            "arr[-1]: last element (negative index) → 'c'.",
        ],
        "variable_changes": [
            {"step": "arr[-1]", "variable": "index meaning", "before": "—", "after": "last element"},
        ],
        "intermediate_outputs": ["a", "c"],
        "final_output": "a\nc",
        "trace_table": [
            {"step": 1, "line": "arr = ['a', 'b', 'c']", "variables": "arr length=3", "output": "list created"},
            {"step": 2, "line": "print(arr[0])", "variables": "index 0", "output": "'a'"},
            {"step": 3, "line": "print(arr[-1])", "variables": "index -1 (last)", "output": "'c'"},
        ],
        "predict_next": _check(
            "For arr = ['a', 'b', 'c'], what is arr[-2]?",
            ["'a'", "'b'", "'c'", "Error"],
            "B",
            "arr[-2] counts from the end: -1='c', -2='b'.",
        ),
        "practice_challenge": {
            "code": "arr = [10, 20, 30, 40]\nprint(arr[-1], arr[-2])",
            "solution": "40 30",
            "explanation": "arr[-1]=40 (last), arr[-2]=30 (second to last).",
        },
    },
    "arr_insert_delete": {
        "title": "Dry Run: Insert and Pop with Shifting",
        "code_example": "arr = [1, 2, 4]\narr.insert(2, 3)\narr.pop(1)\nprint(arr)",
        "initial_state": "arr = [1, 2, 4]; length 3; indexes 0,1,2.",
        "execution_steps": [
            "Start: arr = [1, 2, 4].",
            "insert(2, 3): shift element at index 2 (4) right; place 3 at index 2 → [1, 2, 3, 4].",
            "pop(1): remove element at index 1 (2); shift 3 and 4 left → [1, 3, 4].",
            "print(arr): [1, 3, 4].",
        ],
        "variable_changes": [
            {"step": "insert(2,3)", "variable": "arr", "before": "[1,2,4]", "after": "[1,2,3,4]"},
            {"step": "pop(1)", "variable": "arr", "before": "[1,2,3,4]", "after": "[1,3,4]"},
        ],
        "intermediate_outputs": ["[1, 2, 3, 4]", "[1, 3, 4]"],
        "final_output": "[1, 3, 4]",
        "trace_table": [
            {"step": 1, "line": "arr = [1, 2, 4]", "variables": "arr=[1,2,4]", "output": "initial"},
            {"step": 2, "line": "arr.insert(2, 3)", "variables": "insert 3 at index 2", "output": "[1, 2, 3, 4]"},
            {"step": 3, "line": "arr.pop(1)", "variables": "remove index 1 (2)", "output": "[1, 3, 4]"},
            {"step": 4, "line": "print(arr)", "variables": "arr=[1,3,4]", "output": "[1, 3, 4]"},
        ],
        "predict_next": _check(
            "After insert(2, 3) on [1, 2, 4], what is at index 3?",
            ["2", "3", "4", "Error"],
            "C",
            "4 shifted right to index 3.",
        ),
        "practice_challenge": {
            "code": "arr = [5, 6, 8]\narr.insert(2, 7)\narr.pop(1)\nprint(arr)",
            "solution": "[5, 7, 8]",
            "explanation": "[5,6,8] insert(2,7) → [5,6,7,8]; pop(1) removes 6 → [5,7,8].",
        },
    },
    "arr_searching": {
        "title": "Dry Run: Linear Search",
        "code_example": "def linear_search(arr, target):\n    for i, v in enumerate(arr):\n        if v == target:\n            return i\n    return -1\n\nprint(linear_search([5, 8, 2, 9], 2))",
        "initial_state": "arr=[5,8,2,9]; target=2; index=0.",
        "execution_steps": [
            "i=0, v=5: 5 == 2? No.",
            "i=1, v=8: 8 == 2? No.",
            "i=2, v=2: 2 == 2? Yes → return 2.",
            "print(2) → output 2.",
        ],
        "variable_changes": [
            {"step": "i=2", "variable": "v", "before": "8", "after": "2"},
            {"step": "match", "variable": "result", "before": "searching", "after": "2"},
        ],
        "intermediate_outputs": ["No match (5)", "No match (8)", "Match (2) → return 2"],
        "final_output": "2",
        "trace_table": [
            {"step": 1, "line": "i=0, v=5", "variables": "5 == 2? No", "output": "continue"},
            {"step": 2, "line": "i=1, v=8", "variables": "8 == 2? No", "output": "continue"},
            {"step": 3, "line": "i=2, v=2", "variables": "2 == 2? Yes", "output": "return 2"},
        ],
        "predict_next": _check(
            "If target were 9 instead of 2, which index would be returned?",
            ["0", "1", "2", "3"],
            "D",
            "9 is at index 3 (4th element).",
        ),
        "practice_challenge": {
            "code": "def linear_search(arr, target):\n    for i, v in enumerate(arr):\n        if v == target:\n            return i\n    return -1\n\nprint(linear_search([3, 7, 2], 9))",
            "solution": "-1",
            "explanation": "9 is not in [3, 7, 2], so all elements checked without match → return -1.",
        },
    },
    "arr_complexity": {
        "title": "Dry Run: Cost of Operations",
        "code_example": "arr = [5, 6, 7, 8]\nx = arr[2]      # O(1)\nfor v in arr:    # O(n)\n    print(v)",
        "initial_state": "arr has 4 elements; x unassigned.",
        "execution_steps": [
            "x = arr[2]: direct index access → x = 7; one operation regardless of size.",
            "for v in arr: loop runs 4 times (once per element); 4 print operations.",
            "If arr had 1000 elements, loop would run 1000 times.",
        ],
        "variable_changes": [
            {"step": "x = arr[2]", "variable": "x", "before": "unassigned", "after": "7"},
            {"step": "loop", "variable": "v", "before": "5", "after": "8 (last)"},
        ],
        "intermediate_outputs": ["5", "6", "7", "8"],
        "final_output": "7\n5\n6\n7\n8",
        "trace_table": [
            {"step": 1, "line": "x = arr[2]", "variables": "x=7", "output": "O(1) direct access"},
            {"step": 2, "line": "for v in arr", "variables": "v takes each value", "output": "prints 4 values"},
        ],
        "predict_next": _check(
            "If arr doubled to 8 elements, how many more loop iterations?",
            ["Same (4)", "4 more (8 total)", "Double (8)", "Half (2)"],
            "B",
            "8 elements → 8 iterations, which is 4 more than before.",
        ),
        "practice_challenge": {
            "code": "arr = [1, 2, 3, 4, 5]\nfor v in arr:\n    print(v * 2)",
            "solution": "2\n4\n6\n8\n10",
            "explanation": "Each element doubled and printed: 2,4,6,8,10.",
        },
    },
}

# ===========================================================================
# TOPIC: linked_lists
# ===========================================================================

LINKED_VISUAL = {
    "list_nodes": {
        "title": "Node — Data and Next Pointer",
        "objective": "Visualize a node as a box with data and an arrow to the next node.",
        "diagram_type": "node_box",
        "visual_description": (
            "A node drawn as two connected boxes: left box holds data (e.g., 10), right box "
            "holds 'next' with an arrow pointing to another node or to None/null."
        ),
        "analogy": (
            "Like a treasure hunt clue: each clue tells you the prize (data) and where to find "
            "the next clue (next pointer). The last clue says 'no more clues' (None)."
        ),
        "worked_example": "Node(10) → data=10, next=None; n1.next = n2 links them.",
        "key_takeaways": [
            "A node holds data and a next pointer/reference.",
            "next points to another node or None/null (end of list).",
            "Nodes are not adjacent in memory — they are linked by pointers.",
        ],
        "understanding_check": _check(
            "What does a singly linked list node usually contain?",
            ["Data and a next pointer", "Only data", "Data and two indexes", "Only a pointer"],
            "A",
            "A node stores its data and a pointer/reference to the next node.",
        ),
    },
    "list_singly": {
        "title": "Singly Linked List — Head to Tail",
        "objective": "See the chain from head (first) to tail (last, next=None).",
        "diagram_type": "chain",
        "visual_description": (
            "Nodes drawn as boxes in a row: head → [10] → [20] → [30] → None. Arrows show "
            "next pointers going only forward. Head labeled at start, tail at end."
        ),
        "analogy": (
            "Like a conga line: each person holds the waist of the person in front. You can "
            "move forward but not backward — no one is holding you from behind."
        ),
        "worked_example": "head → 10 → 20 → 30 → None; head=10, tail=30, tail.next=None.",
        "key_takeaways": [
            "Head is the first node; tail is the last (next=None).",
            "Each node points only to the next (one direction).",
            "Traversal moves forward only; cannot go backward.",
        ],
        "understanding_check": _check(
            "In a singly linked list, what is the head?",
            ["The last node", "The first node", "A node with no data", "The middle node"],
            "B",
            "The head is the first node and the usual starting point for traversal.",
        ),
    },
    "list_traversal": {
        "title": "Traversal — Following Next Pointers",
        "objective": "Visit each node by following next pointers until None.",
        "diagram_type": "traversal",
        "visual_description": (
            "A 'current' pointer starts at head. Arrow moves from node to node: [5] → [8] → "
            "[2] → None. At each node, data is processed, then current moves to current.next."
        ),
        "analogy": (
            "Like following a trail of breadcrumbs: you read each crumb (node), then step to "
            "the next one until there are no more crumbs (None)."
        ),
        "worked_example": "current = head; while current: print(current.data); current = current.next",
        "key_takeaways": [
            "Start at head.",
            "Process current node, then move to current.next.",
            "Stop when current is None/null.",
        ],
        "understanding_check": _check(
            "When traversing, when should the loop stop?",
            ["When data is zero", "After one node", "When current is None/null", "When head changes"],
            "C",
            "Stop when current becomes None/null (past the tail).",
        ),
    },
    "list_insertion": {
        "title": "Insertion — Updating Pointers in Order",
        "objective": "See how to insert a node by rewiring next pointers without losing nodes.",
        "diagram_type": "pointer_rewire",
        "visual_description": (
            "List [10] → [20] → [30]. Insert [15] between 10 and 20: first set 15.next = 20, "
            "then set 10.next = 15. Order matters — setting 10.next first would lose 20."
        ),
        "analogy": (
            "Like cutting into a line: you hold the hand of the person ahead of you first, "
            "then the person behind you reaches for your hand. Do it in the wrong order and "
            "you lose the rest of the line."
        ),
        "worked_example": "new_node.next = head.next; head.next = new_node inserts 15 after 10.",
        "key_takeaways": [
            "Set new_node.next first (to preserve the rest of the list).",
            "Then update the previous node's next to point to new_node.",
            "For head insertion, update head after linking.",
        ],
        "understanding_check": _check(
            "When inserting after a node, which step happens first?",
            ["Traverse to tail", "Delete next node", "Set head to None",
             "Set new_node.next to the next node"],
            "D",
            "Set new_node.next first so you don't lose the rest of the list.",
        ),
    },
    "list_deletion": {
        "title": "Deletion — Bypassing a Node",
        "objective": "Remove a node by linking around it.",
        "diagram_type": "bypass",
        "visual_description": (
            "List [10] → [20] → [30]. Delete 20: set 10.next = 30, bypassing 20. Node 20 is "
            "no longer reachable from head. For head deletion: head = head.next."
        ),
        "analogy": (
            "Like removing a person from a line: the person before steps forward to hold the "
            "hand of the person after, and the removed person is no longer in the line."
        ),
        "worked_example": "previous.next = current.next removes current from the chain.",
        "key_takeaways": [
            "To delete middle node: previous.next = current.next (bypass).",
            "To delete head: head = head.next.",
            "You need the previous node because singly linked nodes can't move backward.",
        ],
        "understanding_check": _check(
            "How do you delete a middle node in a singly linked list?",
            ["Make previous.next point to current.next", "Set current.next to previous",
             "Only remove its data", "Move head to tail"],
            "A",
            "Bypass the deleted node by linking previous directly to the next node.",
        ),
    },
}

LINKED_STEPBYSTEP = {
    "list_nodes": {
        "title": "Nodes and Pointers",
        "what_is": (
            "A linked list is built from nodes. Each node stores a value (data) and a "
            "pointer/reference (next) to another node. If there is no next node, next is "
            "None/null. Unlike arrays, nodes don't need to be adjacent in memory."
        ),
        "why_needed": (
            "Linked lists let you add and remove elements without shifting — you just rewire "
            "pointers. Good when you don't know the size upfront or need frequent insertions."
        ),
        "how_it_works": (
            "1. Create a Node class with data and next attributes. 2. Link nodes by setting "
            "node1.next = node2. 3. The last node's next is None/null. 4. Start from head to "
            "access the list."
        ),
        "terminology": ["node", "data", "next pointer", "None/null"],
        "steps": [
            "Create a node class with data and next.",
            "Link nodes by assigning next pointers.",
            "Mark the last node's next as None.",
            "Keep a reference to head to access the list.",
        ],
        "syntax_or_algorithm": (
            "class Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None\n\nn1 = Node(10)\nn2 = Node(20)\nn1.next = n2"
        ),
        "worked_example": "n1 = Node(10); n2 = Node(20); n1.next = n2 → 10 → 20 → None.",
        "common_mistakes": [
            "Forgetting to set next to None for the last node.",
            "Losing the head reference (can't find the list start).",
            "Creating nodes but never linking them.",
        ],
        "complexity": "Access by position: O(n); insertion/deletion at head: O(1).",
        "knowledge_check": [
            _check(
                "What does a singly linked list node contain?",
                ["Data and a next pointer", "Only data", "Data and two indexes", "Only a pointer"],
                "A",
                "Each node stores data and a next pointer/reference.",
            ),
        ],
    },
    "list_singly": {
        "title": "Singly Linked Lists",
        "what_is": (
            "In a singly linked list, each node points only to the next node. Head is the "
            "first node; tail is the last node whose next is None/null. You can move forward "
            "but not backward."
        ),
        "why_needed": (
            "Singly linked lists are simple and memory-efficient. Each node needs only one "
            "pointer, and forward-only traversal matches many algorithms (e.g., processing a "
            "stream)."
        ),
        "how_it_works": (
            "1. Head points to the first node. 2. Each node's next points to the next node. "
            "3. Tail's next is None/null. 4. Follow next pointers from head to traverse."
        ),
        "terminology": ["head", "tail", "singly linked", "one direction"],
        "steps": [
            "Identify head (first node).",
            "Follow next pointers forward.",
            "Identify tail (next is None).",
            "Stop traversal at None.",
        ],
        "syntax_or_algorithm": (
            "head = Node(10)\nhead.next = Node(20)\nhead.next.next = Node(30)\n# head -> 10 -> 20 -> 30 -> None"
        ),
        "worked_example": "head=10, tail=30, tail.next=None.",
        "common_mistakes": [
            "Trying to traverse backward (no previous pointer).",
            "Losing head (can't restart traversal).",
            "Forgetting tail.next = None (infinite loop risk).",
        ],
        "complexity": "Traversal: O(n); head insertion: O(1); tail insertion: O(n) without tail pointer.",
        "knowledge_check": [
            _check(
                "What makes a linked list singly linked?",
                ["Each node points only to the next node", "It has only one node",
                 "It stores only one data type", "It can be traversed both ways"],
                "A",
                "One forward pointer per node, one-direction traversal.",
            ),
        ],
    },
    "list_traversal": {
        "title": "Traversal",
        "what_is": (
            "Traversal visits every node by starting at head and following next pointers "
            "until current becomes None/null. At each step, process the current node's data."
        ),
        "why_needed": (
            "You need traversal to read, search, or modify every element — e.g., printing all "
            "values, finding the maximum, or counting nodes."
        ),
        "how_it_works": (
            "1. Set current = head. 2. While current is not None: process current.data, then "
            "current = current.next. 3. Loop ends when current is None."
        ),
        "terminology": ["current pointer", "visit", "loop", "None/null"],
        "steps": [
            "Start current at head.",
            "Process the current node.",
            "Move current to current.next.",
            "Repeat until current is None.",
        ],
        "syntax_or_algorithm": (
            "current = head\nwhile current is not None:\n    print(current.data)\n    current = current.next"
        ),
        "worked_example": "List 5 → 8 → 2 → None: visits 5, 8, 2 in order.",
        "common_mistakes": [
            "Forgetting to update current (infinite loop).",
            "Losing head before traversal.",
            "Processing None (attribute error).",
        ],
        "complexity": "O(n) time, O(1) extra space.",
        "knowledge_check": [
            _check(
                "When traversing, when should the loop stop?",
                ["When data is zero", "After one node", "When current is None/null", "When head changes"],
                "C",
                "Stop when current becomes None/null (past the tail node).",
            ),
        ],
    },
    "list_insertion": {
        "title": "Insertion",
        "what_is": (
            "Insertion adds a new node by creating it and adjusting next pointers. The order "
            "of pointer updates matters — set new_node.next first, then link the previous node."
        ),
        "why_needed": (
            "Adding elements is a core list operation. Linked lists excel here because you "
            "don't shift elements — you just rewire two pointers."
        ),
        "how_it_works": (
            "1. Create the new node. 2. Set new_node.next to the node that should follow it. "
            "3. Update the previous node's next to point to new_node. 4. For head insertion, "
            "update head last."
        ),
        "terminology": ["new node", "pointer update", "head insertion", "middle insertion"],
        "steps": [
            "Create the new node.",
            "Set new_node.next to the next node (preserve the chain).",
            "Update previous.next to point to new_node.",
            "Update head if inserting at the beginning.",
        ],
        "syntax_or_algorithm": (
            "new_node = Node(15)\nnew_node.next = head.next  # point to 20\nhead.next = new_node       # 10 now points to 15"
        ),
        "worked_example": "Insert 15 after 10 in 10 → 20: 10 → 15 → 20.",
        "common_mistakes": [
            "Setting previous.next before new_node.next (loses the chain).",
            "Forgetting to update head on head insertion.",
            "Not creating the node first.",
        ],
        "complexity": "Head insertion: O(1); middle insertion: O(n) to find position.",
        "knowledge_check": [
            _check(
                "To insert a new node at the head, what should you do?",
                ["Set new_node.next to None always", "Point old head.next to new_node only",
                 "Point new_node.next to old head, then update head", "Replace the tail"],
                "C",
                "New node links to old head, then head becomes the new node.",
            ),
        ],
    },
    "list_deletion": {
        "title": "Deletion",
        "what_is": (
            "Deletion removes a node by changing pointers so no node points to it. For a "
            "middle node, previous.next = current.next bypasses it. For head, head = head.next."
        ),
        "why_needed": (
            "Removing elements is essential for maintaining a list. Bypassing via pointers "
            "avoids shifting data — just rewire around the deleted node."
        ),
        "how_it_works": (
            "1. Find the node to delete and its previous node. 2. Set previous.next = "
            "current.next (bypass). 3. For head deletion: head = head.next. 4. The deleted "
            "node is no longer reachable."
        ),
        "terminology": ["bypass", "previous node", "head deletion", "reconnect"],
        "steps": [
            "Locate the node and its previous node.",
            "Link previous.next to current.next (bypass current).",
            "Update head if deleting the first node.",
            "The deleted node becomes unreachable (garbage collected).",
        ],
        "syntax_or_algorithm": (
            "# delete node with value 20 from 10 -> 20 -> 30\nprevious = head\ncurrent = head.next\nprevious.next = current.next  # 10 -> 30"
        ),
        "worked_example": "Delete 20 from 10→20→30: 10.next = 30 → 10→30.",
        "common_mistakes": [
            "Not keeping the previous node (can't bypass in singly linked).",
            "Forgetting to update head on head deletion.",
            "Creating dangling references.",
        ],
        "complexity": "Head deletion: O(1); middle deletion: O(n) to find position.",
        "knowledge_check": [
            _check(
                "Why do you need the previous node when deleting a middle node?",
                ["To reconnect previous.next to current.next", "To move backward from current",
                 "To create a new head", "To change the node's data type"],
                "A",
                "Singly linked nodes have no backward pointer, so previous is needed to bypass.",
            ),
        ],
    },
}

LINKED_DRYRUN = {
    "list_nodes": {
        "title": "Dry Run: Creating and Linking Nodes",
        "code_example": "class Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None\n\nn1 = Node(10)\nn2 = Node(20)\nn1.next = n2",
        "initial_state": "No nodes exist yet.",
        "execution_steps": [
            "n1 = Node(10): create node with data=10, next=None.",
            "n2 = Node(20): create node with data=20, next=None.",
            "n1.next = n2: n1 now points to n2.",
            "Result: n1(10) → n2(20) → None.",
        ],
        "variable_changes": [
            {"step": "n1.next = n2", "variable": "n1.next", "before": "None", "after": "n2"},
        ],
        "intermediate_outputs": ["n1(10) → None", "n1(10) → n2(20) → None"],
        "final_output": "Linked list: 10 → 20 → None",
        "trace_table": [
            {"step": 1, "line": "n1 = Node(10)", "variables": "n1.data=10, n1.next=None", "output": "node 10 created"},
            {"step": 2, "line": "n2 = Node(20)", "variables": "n2.data=20, n2.next=None", "output": "node 20 created"},
            {"step": 3, "line": "n1.next = n2", "variables": "n1.next=n2", "output": "linked 10→20"},
        ],
        "predict_next": _check(
            "After n1.next = n2, what is n1.next.data?",
            ["10", "20", "None", "Error"],
            "B",
            "n1.next points to n2, whose data is 20.",
        ),
        "practice_challenge": {
            "code": "class Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None\n\na = Node(5)\nb = Node(8)\na.next = b",
            "solution": "a.data=5, a.next.data=8",
            "explanation": "a holds 5; a.next points to b, whose data is 8.",
        },
    },
    "list_singly": {
        "title": "Dry Run: Singly Linked List Chain",
        "code_example": "head = Node(10)\nhead.next = Node(20)\nhead.next.next = Node(30)",
        "initial_state": "Empty; about to build head → 10 → 20 → 30 → None.",
        "execution_steps": [
            "head = Node(10): head points to node with data 10.",
            "head.next = Node(20): 10's next points to node with data 20.",
            "head.next.next = Node(30): 20's next points to node with data 30.",
            "30's next is None (default).",
            "Chain: head(10) → 20 → 30 → None.",
        ],
        "variable_changes": [
            {"step": "head.next", "variable": "head.next", "before": "None", "after": "node(20)"},
            {"step": "head.next.next", "variable": "head.next.next", "before": "None", "after": "node(30)"},
        ],
        "intermediate_outputs": ["head → 10", "head → 10 → 20", "head → 10 → 20 → 30"],
        "final_output": "head=10, tail=30, tail.next=None",
        "trace_table": [
            {"step": 1, "line": "head = Node(10)", "variables": "head.data=10", "output": "head is node 10"},
            {"step": 2, "line": "head.next = Node(20)", "variables": "head.next.data=20", "output": "10→20"},
            {"step": 3, "line": "head.next.next = Node(30)", "variables": "head.next.next.data=30", "output": "20→30"},
        ],
        "predict_next": _check(
            "In head → 10 → 20 → 30 → None, what is tail.next?",
            ["10", "20", "None/null", "30"],
            "C",
            "The tail (30) has next = None.",
        ),
        "practice_challenge": {
            "code": "head = Node(1)\nhead.next = Node(2)\nhead.next.next = Node(3)",
            "solution": "head.data=1, head.next.data=2, head.next.next.data=3",
            "explanation": "Chain of three nodes: 1 → 2 → 3 → None.",
        },
    },
    "list_traversal": {
        "title": "Dry Run: Traversing a Linked List",
        "code_example": "current = head\nwhile current is not None:\n    print(current.data)\n    current = current.next",
        "initial_state": "List 5 → 8 → 2 → None; current = head.",
        "execution_steps": [
            "current = head (node with 5).",
            "Loop: current not None → print 5; current = current.next (node with 8).",
            "Loop: current not None → print 8; current = current.next (node with 2).",
            "Loop: current not None → print 2; current = current.next (None).",
            "Loop: current is None → exit.",
        ],
        "variable_changes": [
            {"step": "loop iteration 1", "variable": "current", "before": "node(5)", "after": "node(8)"},
            {"step": "loop iteration 3", "variable": "current", "before": "node(2)", "after": "None"},
        ],
        "intermediate_outputs": ["5", "8", "2"],
        "final_output": "5\n8\n2",
        "trace_table": [
            {"step": 1, "line": "current = head", "variables": "current=node(5)", "output": "start at head"},
            {"step": 2, "line": "print(current.data)", "variables": "current.data=5", "output": "print 5"},
            {"step": 3, "line": "current = current.next", "variables": "current=node(8)", "output": "move to next"},
            {"step": 4, "line": "while check", "variables": "current=None", "output": "exit loop"},
        ],
        "predict_next": _check(
            "After printing 8 and moving to current.next, what is current?",
            ["node(5)", "node(2)", "None", "head"],
            "B",
            "current moves from 8 to its next, which is node(2).",
        ),
        "practice_challenge": {
            "code": "current = head\nwhile current is not None:\n    print(current.data)\n    current = current.next",
            "solution": "Prints each node's data in order from head to tail.",
            "explanation": "Standard traversal visits every node exactly once.",
        },
    },
    "list_insertion": {
        "title": "Dry Run: Inserting a Node",
        "code_example": "new_node = Node(15)\nnew_node.next = head.next  # point to 20\nhead.next = new_node       # 10 now points to 15",
        "initial_state": "List 10 → 20 → 30; inserting 15 between 10 and 20.",
        "execution_steps": [
            "new_node = Node(15): new node data=15, next=None.",
            "new_node.next = head.next: 15.next points to 20 (preserve chain).",
            "head.next = new_node: 10.next now points to 15.",
            "Result: 10 → 15 → 20 → 30.",
        ],
        "variable_changes": [
            {"step": "new_node.next = head.next", "variable": "new_node.next", "before": "None", "after": "node(20)"},
            {"step": "head.next = new_node", "variable": "head.next", "before": "node(20)", "after": "node(15)"},
        ],
        "intermediate_outputs": ["10 → 15 → 20 → 30"],
        "final_output": "10 → 15 → 20 → 30",
        "trace_table": [
            {"step": 1, "line": "new_node = Node(15)", "variables": "new_node.data=15", "output": "node created"},
            {"step": 2, "line": "new_node.next = head.next", "variables": "new_node.next=20", "output": "preserve chain"},
            {"step": 3, "line": "head.next = new_node", "variables": "head.next=15", "output": "link 10→15"},
        ],
        "predict_next": _check(
            "After head.next = new_node, what is head.next.data?",
            ["10", "15", "20", "30"],
            "B",
            "head.next now points to new_node, whose data is 15.",
        ),
        "practice_challenge": {
            "code": "new_node = Node(99)\nnew_node.next = head\nhead = new_node",
            "solution": "head.data=99, head.next.data=10 (old head)",
            "explanation": "99 becomes the new head, pointing to the old head (10).",
        },
    },
    "list_deletion": {
        "title": "Dry Run: Deleting a Node",
        "code_example": "previous = head        # node 10\ncurrent = head.next    # node 20\nprevious.next = current.next  # 10 -> 30",
        "initial_state": "List 10 → 20 → 30; deleting node 20.",
        "execution_steps": [
            "previous = head (node with 10).",
            "current = head.next (node with 20).",
            "previous.next = current.next: 10.next now points to 30 (bypass 20).",
            "Result: 10 → 30 → None; node 20 unreachable.",
        ],
        "variable_changes": [
            {"step": "previous.next = current.next", "variable": "previous.next", "before": "node(20)", "after": "node(30)"},
        ],
        "intermediate_outputs": ["10 → 30 → None"],
        "final_output": "Node 20 removed; list is 10 → 30 → None",
        "trace_table": [
            {"step": 1, "line": "previous = head", "variables": "previous=node(10)", "output": "mark previous"},
            {"step": 2, "line": "current = head.next", "variables": "current=node(20)", "output": "mark target"},
            {"step": 3, "line": "previous.next = current.next", "variables": "10.next=30", "output": "bypass 20"},
        ],
        "predict_next": _check(
            "After previous.next = current.next, what is head.next.next.data?",
            ["10", "20", "30", "None"],
            "C",
            "head (10) → next (30), so head.next.next.data = 30.",
        ),
        "practice_challenge": {
            "code": "head = head.next",
            "solution": "head now points to the second node (old head.next).",
            "explanation": "Head deletion: move head to the next node.",
        },
    },
}

# ===========================================================================
# TOPIC: stacks
# ===========================================================================

STACK_VISUAL = {
    "stack_lifo": {
        "title": "LIFO — Last In, First Out",
        "objective": "Visualize a stack where the last item pushed is the first removed.",
        "diagram_type": "stack_vertical",
        "visual_description": (
            "Items drawn as stacked plates: push adds to top, pop removes from top. "
            "Push A, B, C → stack [A, B, C] with C on top. Pop → C removed first."
        ),
        "analogy": (
            "Like a stack of cafeteria trays: the last tray placed on top is the first one "
            "someone takes off."
        ),
        "worked_example": "Push A, B, C → pop returns C, then B, then A.",
        "key_takeaways": [
            "Last-In, First-Out (LIFO) order.",
            "Push adds to top; pop removes from top.",
            "Only the top element is accessible.",
        ],
        "understanding_check": _check(
            "Which statement best describes a stack?",
            ["Last in, first out", "First in, first out", "Items removed randomly", "Largest item removed first"],
            "A",
            "A stack follows LIFO: last pushed is first popped.",
        ),
    },
    "stack_push": {
        "title": "Push Operation",
        "objective": "See how push adds an element to the top.",
        "diagram_type": "push_add",
        "visual_description": (
            "Stack [10, 20] shown. Push 30: new plate placed on top → [10, 20, 30]. 30 is "
            "now the top; 20 is below it."
        ),
        "analogy": (
            "Like placing a new book on top of a pile — it becomes the top book, and the pile "
            "grows by one."
        ),
        "worked_example": "stack = [10, 20]; stack.append(30) → [10, 20, 30], top is 30.",
        "key_takeaways": [
            "Push adds to the top only.",
            "New element becomes the new top.",
            "Stack size increases by one.",
        ],
        "understanding_check": _check(
            "What does the push operation do?",
            ["Removes the top element", "Adds an element to the top", "Reads the bottom element", "Sorts the stack"],
            "B",
            "Push adds a new element at the top of the stack.",
        ),
    },
    "stack_pop": {
        "title": "Pop Operation",
        "objective": "See how pop removes and returns the top element.",
        "diagram_type": "pop_remove",
        "visual_description": (
            "Stack [10, 20, 30] with 30 on top. Pop removes 30 → [10, 20] with 20 now on top. "
            "30 is returned to the caller."
        ),
        "analogy": (
            "Like taking the top plate off a stack — you get that plate, and the one beneath "
            "it becomes the new top."
        ),
        "worked_example": "stack = [10, 20, 30]; pop() → returns 30, stack is [10, 20].",
        "key_takeaways": [
            "Pop removes the top element and returns it.",
            "The element below becomes the new top.",
            "Popping an empty stack is an error.",
        ],
        "understanding_check": _check(
            "After pushing 5, 8, 3 onto an empty stack, what does pop return?",
            ["5", "8", "3", "An empty stack"],
            "C",
            "3 was pushed last, so pop returns 3 first.",
        ),
    },
    "stack_peek": {
        "title": "Peek Operation",
        "objective": "View the top element without removing it.",
        "diagram_type": "peek_view",
        "visual_description": (
            "Stack [10, 20, 30] shown. An eye symbol looks at 30 (top) but doesn't remove it. "
            "Stack remains [10, 20, 30] after peek."
        ),
        "analogy": (
            "Like peeking at the top card of a deck without taking it — you see it, but the "
            "deck stays the same."
        ),
        "worked_example": "stack = [10, 20, 30]; top = stack[-1] → top is 30, stack unchanged.",
        "key_takeaways": [
            "Peek returns the top without removing it.",
            "Stack contents and size stay the same.",
            "Useful for inspecting before deciding to pop.",
        ],
        "understanding_check": _check(
            "What does peek return for stack [4, 7, 9] (top is 9)?",
            ["4, and removes it", "9, and removes it", "7, without removing it", "9, without removing it"],
            "D",
            "Peek inspects the top element (9) but leaves the stack unchanged.",
        ),
    },
    "stack_applications": {
        "title": "Stack Applications",
        "objective": "Recognize real problems that match LIFO behavior.",
        "diagram_type": "use_cases",
        "visual_description": (
            "Three icons: undo (arrow curving back), brackets (matched pairs), function calls "
            "(nested boxes). Each shows LIFO: most recent first."
        ),
        "analogy": (
            "Like undo in an editor: your last action is the first one reversed."
        ),
        "worked_example": "Undo history: push actions, pop to undo most recent first.",
        "key_takeaways": [
            "Undo/redo reverses most recent first (LIFO).",
            "Backtracking explores most recent choice first.",
            "Balanced brackets match most recent open first.",
        ],
        "understanding_check": _check(
            "Which problem is a natural fit for a stack?",
            ["Serving customers in arrival order", "Undoing the most recent edit",
             "Finding the smallest value in a list", "Storing records by ID"],
            "B",
            "Undo reverses the most recent action first — LIFO behavior.",
        ),
    },
}

STACK_STEPBYSTEP = {
    "stack_lifo": {
        "title": "LIFO Principle",
        "what_is": (
            "A stack follows Last-In, First-Out (LIFO): the last element pushed is the first "
            "one removed. New elements go on top; removals come from the top."
        ),
        "why_needed": (
            "LIFO is useful when you need to reverse order — undo actions, backtrack, match "
            "nested structures like brackets or function calls."
        ),
        "how_it_works": (
            "1. Push adds an element to the top. 2. Pop removes the top element. 3. The most "
            "recently pushed element is always at the top and removed first."
        ),
        "terminology": ["LIFO", "top", "order", "stack"],
        "steps": [
            "Push elements onto the stack.",
            "The last pushed element is on top.",
            "Pop removes the top element.",
            "Repeat until the stack is empty.",
        ],
        "syntax_or_algorithm": (
            "stack = []\nstack.append('A')\nstack.append('B')\nstack.append('C')\nprint(stack.pop())  # C"
        ),
        "worked_example": "Push A, B, C → pop returns C.",
        "common_mistakes": [
            "Thinking pop removes from the bottom.",
            "Assuming FIFO behavior (that's a queue).",
            "Popping an empty stack.",
        ],
        "complexity": "Push: O(1); Pop: O(1); Peek: O(1).",
        "knowledge_check": [
            _check(
                "Start empty. Push A, push B, pop, push C. What is the top?",
                ["A", "B", "C", "Empty"],
                "C",
                "After A,B top is B; pop removes B leaving A; push C makes C the top.",
            ),
        ],
    },
    "stack_push": {
        "title": "Push Operation",
        "what_is": (
            "Push adds a new element to the top of the stack. After push, the new element is "
            "the top item and the stack size increases by one."
        ),
        "why_needed": (
            "Push is how you build up a stack — adding items to be processed in reverse order later."
        ),
        "how_it_works": (
            "1. Create the element. 2. Place it at the top of the stack. 3. It becomes the "
            "new top. 4. Stack size grows by one."
        ),
        "terminology": ["push", "top", "insert", "grow"],
        "steps": [
            "Prepare the element to add.",
            "Add it at the top.",
            "It becomes the new top.",
            "Size increases by one.",
        ],
        "syntax_or_algorithm": (
            "stack = [10, 20]\nstack.append(30)  # push 30\n# stack is now [10, 20, 30], top is 30"
        ),
        "worked_example": "Push 30 onto [10, 20] → [10, 20, 30].",
        "common_mistakes": [
            "Adding to the bottom instead of the top.",
            "Forgetting that push changes the top.",
        ],
        "complexity": "O(1) — adds at the end of a list.",
        "knowledge_check": [
            _check(
                "Stack is [2, 4] with top 4. After push(6), what is the stack?",
                ["[2, 4, 6]", "[6, 2, 4]", "[2, 6, 4]", "[2, 4]"],
                "A",
                "Push places 6 at the top → [2, 4, 6].",
            ),
        ],
    },
    "stack_pop": {
        "title": "Pop Operation",
        "what_is": (
            "Pop removes the top element from the stack and returns it. After pop, the "
            "element below becomes the new top, and size decreases by one."
        ),
        "why_needed": (
            "Pop is how you retrieve items from a stack in LIFO order — the most recently "
            "added item comes back first."
        ),
        "how_it_works": (
            "1. Identify the top element. 2. Remove it from the stack. 3. Return its value. "
            "4. The element below becomes the new top."
        ),
        "terminology": ["pop", "remove", "return", "top"],
        "steps": [
            "Check the stack is not empty.",
            "Remove the top element.",
            "Return its value.",
            "The next element becomes top.",
        ],
        "syntax_or_algorithm": (
            "stack = [10, 20, 30]\nvalue = stack.pop()  # removes 30\n# value is 30, stack is [10, 20]"
        ),
        "worked_example": "Pop [10, 20, 30] → returns 30, stack is [10, 20].",
        "common_mistakes": [
            "Popping from an empty stack (underflow error).",
            "Forgetting that pop returns a value.",
        ],
        "complexity": "O(1) — removes from the end of a list.",
        "knowledge_check": [
            _check(
                "What happens when you pop from an empty stack?",
                ["Returns 0", "Returns the bottom", "A new element is created", "It is an error/underflow"],
                "D",
                "Popping an empty stack causes underflow — no element to remove.",
            ),
        ],
    },
    "stack_peek": {
        "title": "Peek Operation",
        "what_is": (
            "Peek returns the value at the top of the stack without removing it. The stack "
            "contents and size stay exactly the same."
        ),
        "why_needed": (
            "Peek lets you inspect the next item before deciding whether to pop it — useful "
            "for checking balanced brackets or the next action to undo."
        ),
        "how_it_works": (
            "1. Look at the top element. 2. Return its value. 3. Do NOT remove it. 4. Stack "
            "is unchanged."
        ),
        "terminology": ["peek", "top", "inspect", "non-destructive"],
        "steps": [
            "Identify the top element.",
            "Return its value without removing.",
            "Stack stays the same.",
        ],
        "syntax_or_algorithm": (
            "stack = [10, 20, 30]\ntop = stack[-1]  # peek\n# top is 30, stack is still [10, 20, 30]"
        ),
        "worked_example": "Peek [10, 20, 30] → returns 30, stack unchanged.",
        "common_mistakes": [
            "Confusing peek with pop (peek doesn't remove).",
            "Thinking stack size changes after peek.",
        ],
        "complexity": "O(1) — reads the last element.",
        "knowledge_check": [
            _check(
                "After peeking at the top of stack [1, 5, 8], what is the stack?",
                ["[1, 5]", "[1, 5, 8]", "[5, 8]", "[8]"],
                "B",
                "Peek does not remove elements — stack unchanged.",
            ),
        ],
    },
    "stack_applications": {
        "title": "Stack Applications",
        "what_is": (
            "Stacks fit problems where the most recent action/item must be handled first. "
            "Common uses: undo/redo, backtracking, balanced brackets, function call management."
        ),
        "why_needed": (
            "These problems naturally have LIFO structure — reversing order is the point."
        ),
        "how_it_works": (
            "1. Push actions as they happen. 2. To undo, pop the most recent action. 3. For "
            "brackets, push open brackets, pop on close — if mismatch or stack not empty at "
            "end, unbalanced."
        ),
        "terminology": ["undo", "backtracking", "brackets", "function calls"],
        "steps": [
            "Identify if LIFO behavior is needed.",
            "Use push to add actions/items.",
            "Use pop to reverse (undo/backtrack).",
            "Check stack empty at end for bracket matching.",
        ],
        "syntax_or_algorithm": (
            "history = []\nhistory.append('type A')\nhistory.append('type B')\nhistory.pop()  # undo: removes 'type B'"
        ),
        "worked_example": "Undo 'type B' first (most recent), then 'type A'.",
        "common_mistakes": [
            "Using a queue when LIFO is needed (order would be wrong).",
            "Not checking for empty stack before pop.",
        ],
        "complexity": "All operations O(1).",
        "knowledge_check": [
            _check(
                "Why are stacks useful for checking balanced brackets?",
                ["Brackets are sorted by value", "Brackets are processed randomly",
                 "All brackets close at the end", "The most recent open bracket must close first"],
                "D",
                "Latest opening bracket matches first — LIFO.",
            ),
        ],
    },
}

STACK_DRYRUN = {
    "stack_lifo": {
        "title": "Dry Run: LIFO Push/Pop Sequence",
        "code_example": "stack = []\nstack.append('A')\nstack.append('B')\nstack.append('C')\nprint(stack.pop())  # C",
        "initial_state": "Empty stack; top = None.",
        "execution_steps": [
            "Push A: stack = [A], top = A.",
            "Push B: stack = [A, B], top = B.",
            "Push C: stack = [A, B, C], top = C.",
            "Pop: removes C (top), returns C; stack = [A, B], top = B.",
        ],
        "variable_changes": [
            {"step": "push C", "variable": "top", "before": "B", "after": "C"},
            {"step": "pop", "variable": "top", "before": "C", "after": "B"},
        ],
        "intermediate_outputs": ["[A]", "[A, B]", "[A, B, C]", "C"],
        "final_output": "C",
        "trace_table": [
            {"step": 1, "line": "stack.append('A')", "variables": "stack=[A]", "output": "push A"},
            {"step": 2, "line": "stack.append('B')", "variables": "stack=[A,B]", "output": "push B"},
            {"step": 3, "line": "stack.append('C')", "variables": "stack=[A,B,C]", "output": "push C"},
            {"step": 4, "line": "stack.pop()", "variables": "removed=C", "output": "return C"},
        ],
        "predict_next": _check(
            "After popping C, what is the new top?",
            ["A", "B", "C", "Empty"],
            "B",
            "B was below C, so it becomes top after C is removed.",
        ),
        "practice_challenge": {
            "code": "stack = []\nstack.append(1)\nstack.append(2)\nstack.append(3)\nprint(stack.pop(), stack.pop())",
            "solution": "3 2",
            "explanation": "Pop returns 3 (last pushed), then 2 (next last).",
        },
    },
    "stack_push": {
        "title": "Dry Run: Push Builds the Stack",
        "code_example": "stack = [10, 20]\nstack.append(30)  # push 30",
        "initial_state": "stack = [10, 20], top = 20.",
        "execution_steps": [
            "Push 30: place at top of stack.",
            "stack = [10, 20, 30], top = 30.",
            "Size grew from 2 to 3.",
        ],
        "variable_changes": [
            {"step": "push 30", "variable": "stack", "before": "[10,20]", "after": "[10,20,30]"},
            {"step": "push 30", "variable": "top", "before": "20", "after": "30"},
        ],
        "intermediate_outputs": ["[10, 20, 30]"],
        "final_output": "[10, 20, 30]",
        "trace_table": [
            {"step": 1, "line": "stack = [10, 20]", "variables": "stack=[10,20], top=20", "output": "initial"},
            {"step": 2, "line": "stack.append(30)", "variables": "top=30", "output": "push 30"},
        ],
        "predict_next": _check(
            "After push(6) on [2, 4], what is at index 2 (top)?",
            ["2", "4", "6", "Error"],
            "C",
            "6 is pushed to the top → index 2.",
        ),
        "practice_challenge": {
            "code": "stack = []\nstack.append('X')\nstack.append('Y')\nprint(stack[-1])",
            "solution": "Y",
            "explanation": "Top after pushes X, Y is Y.",
        },
    },
    "stack_pop": {
        "title": "Dry Run: Pop Returns the Top",
        "code_example": "stack = [10, 20, 30]\nvalue = stack.pop()  # removes 30",
        "initial_state": "stack = [10, 20, 30], top = 30.",
        "execution_steps": [
            "Identify top: 30.",
            "Remove 30 from stack.",
            "Return 30.",
            "stack = [10, 20], new top = 20.",
        ],
        "variable_changes": [
            {"step": "pop", "variable": "stack", "before": "[10,20,30]", "after": "[10,20]"},
            {"step": "pop", "variable": "top", "before": "30", "after": "20"},
            {"step": "pop", "variable": "value", "before": "unassigned", "after": "30"},
        ],
        "intermediate_outputs": ["30"],
        "final_output": "value = 30, stack = [10, 20]",
        "trace_table": [
            {"step": 1, "line": "stack = [10, 20, 30]", "variables": "top=30", "output": "initial"},
            {"step": 2, "line": "value = stack.pop()", "variables": "value=30, top=20", "output": "pop 30"},
        ],
        "predict_next": _check(
            "After popping [10, 20, 30], what is the new top?",
            ["10", "20", "30", "Empty"],
            "B",
            "20 was below 30, becomes top after pop.",
        ),
        "practice_challenge": {
            "code": "stack = [5, 8]\nvalue = stack.pop()\nprint(value, stack)",
            "solution": "8 [5]",
            "explanation": "Pop returns 8, stack becomes [5].",
        },
    },
    "stack_peek": {
        "title": "Dry Run: Peek Without Removing",
        "code_example": "stack = [10, 20, 30]\ntop = stack[-1]  # peek",
        "initial_state": "stack = [10, 20, 30], top = 30.",
        "execution_steps": [
            "Access last element: stack[-1] = 30.",
            "Assign to top: top = 30.",
            "Stack unchanged: [10, 20, 30].",
        ],
        "variable_changes": [
            {"step": "peek", "variable": "top", "before": "unassigned", "after": "30"},
            {"step": "peek", "variable": "stack", "before": "[10,20,30]", "after": "[10,20,30]"},
        ],
        "intermediate_outputs": ["top = 30"],
        "final_output": "top = 30, stack = [10, 20, 30]",
        "trace_table": [
            {"step": 1, "line": "stack = [10, 20, 30]", "variables": "top=30", "output": "initial"},
            {"step": 2, "line": "top = stack[-1]", "variables": "top=30", "output": "peek 30"},
        ],
        "predict_next": _check(
            "After peek on [1, 5, 8], what is the stack?",
            ["[1, 5]", "[1, 5, 8]", "[5, 8]", "[8]"],
            "B",
            "Peek doesn't change the stack.",
        ),
        "practice_challenge": {
            "code": "stack = [7, 4]\ntop = stack[-1]\nvalue = stack.pop()\nprint(top, value)",
            "solution": "4 4",
            "explanation": "Peek returns 4 (top), then pop also returns 4.",
        },
    },
    "stack_applications": {
        "title": "Dry Run: Undo with a Stack",
        "code_example": "history = []\nhistory.append('type A')\nhistory.append('type B')\nhistory.pop()  # undo",
        "initial_state": "Empty history stack.",
        "execution_steps": [
            "Append 'type A': history = ['type A'].",
            "Append 'type B': history = ['type A', 'type B'].",
            "Pop: removes 'type B' (most recent), returns 'type B'.",
            "history = ['type A'] (only A remains).",
        ],
        "variable_changes": [
            {"step": "append B", "variable": "history", "before": "['type A']", "after": "['type A','type B']"},
            {"step": "pop", "variable": "history", "before": "['type A','type B']", "after": "['type A']"},
        ],
        "intermediate_outputs": ["['type A']", "['type A', 'type B']", "'type B'"],
        "final_output": "Undid 'type B'; history = ['type A']",
        "trace_table": [
            {"step": 1, "line": "history.append('type A')", "variables": "history=['type A']", "output": "push A"},
            {"step": 2, "line": "history.append('type B')", "variables": "history=['type A','type B']", "output": "push B"},
            {"step": 3, "line": "history.pop()", "variables": "removed='type B'", "output": "undo B"},
        ],
        "predict_next": _check(
            "After undoing 'type B', what can be undone next?",
            ["'type A'", "'type C'", "Nothing", "Everything"],
            "A",
            "'type A' is now the top (most recent remaining).",
        ),
        "practice_challenge": {
            "code": "history = []\nhistory.append('open file')\nhistory.append('edit text')\nprint(history.pop())",
            "solution": "edit text",
            "explanation": "Undo reverses most recent: 'edit text' was last, undone first.",
        },
    },
}

# ===========================================================================
# TOPIC: queues
# ===========================================================================

QUEUE_VISUAL = {
    "queue_fifo": {
        "title": "FIFO — First In, First Out",
        "objective": "Visualize a queue where the first item added is the first removed.",
        "diagram_type": "queue_line",
        "visual_description": (
            "People drawn in a line: front at left, rear at right. New people join at the "
            "rear (right); service happens at the front (left). First in line is served first."
        ),
        "analogy": (
            "Like customers at a checkout: the person who arrived first is served first."
        ),
        "worked_example": "Enqueue 1, 2, 3 → dequeue returns 1.",
        "key_takeaways": [
            "First-In, First-Out (FIFO) order.",
            "Enqueue adds at rear; dequeue removes from front.",
            "Order is preserved — arrival order = service order.",
        ],
        "understanding_check": _check(
            "What does FIFO mean in a queue?",
            ["First In, First Out", "First In, Final Out", "Fast In, Fast Out", "First Item, Frequent Output"],
            "A",
            "FIFO: first element added is first removed.",
        ),
    },
    "queue_enqueue": {
        "title": "Enqueue Operation",
        "objective": "See how enqueue adds an element to the rear.",
        "diagram_type": "enqueue_add",
        "visual_description": (
            "Queue [10, 20] shown. Enqueue 30: new person joins at rear → [10, 20, 30]. "
            "10 stays at front; 30 is now rear."
        ),
        "analogy": (
            "Like joining the back of a line — you're the last to be served."
        ),
        "worked_example": "queue = [10, 20]; queue.append(30) → [10, 20, 30].",
        "key_takeaways": [
            "Enqueue adds at the rear only.",
            "Front element stays the same (unless queue was empty).",
            "Size increases by one.",
        ],
        "understanding_check": _check(
            "Where is a new element placed during enqueue?",
            ["At the front", "At the rear", "In the middle", "It replaces the front"],
            "B",
            "Enqueue inserts at the rear.",
        ),
    },
    "queue_dequeue": {
        "title": "Dequeue Operation",
        "objective": "See how dequeue removes the front element.",
        "diagram_type": "dequeue_remove",
        "visual_description": (
            "Queue [10, 20, 30] shown. Dequeue removes 10 (front) → [20, 30]. 20 becomes "
            "the new front. 10 is returned."
        ),
        "analogy": (
            "Like the first person in line being called to the counter — they leave, and the "
            "next person moves up."
        ),
        "worked_example": "queue = [10, 20, 30]; pop(0) → returns 10, queue is [20, 30].",
        "key_takeaways": [
            "Dequeue removes the front element and returns it.",
            "The next element becomes the new front.",
            "Size decreases by one.",
        ],
        "understanding_check": _check(
            "What does dequeue remove from a non-empty queue?",
            ["The rear element", "A random element", "The front element", "All elements at once"],
            "C",
            "Dequeue removes the front (oldest) element.",
        ),
    },
    "queue_front_rear": {
        "title": "Front and Rear",
        "objective": "Identify where elements enter (rear) and leave (front).",
        "diagram_type": "front_rear",
        "visual_description": (
            "Queue [10, 20, 30] with arrows: front arrow points to 10 (left), rear arrow "
            "points to 30 (right). Enqueue at rear arrow, dequeue at front arrow."
        ),
        "analogy": (
            "Like a ticket line: front is where tickets are handed out, rear is where new "
            "people join."
        ),
        "worked_example": "queue = [10, 20, 30]; front=10, rear=30.",
        "key_takeaways": [
            "Front = where dequeue removes.",
            "Rear = where enqueue adds.",
            "With one element, front and rear are the same.",
        ],
        "understanding_check": _check(
            "In queue [5, 8, 12], which values are front and rear?",
            ["Front is 12, rear is 5", "Front is 5, rear is 8", "Front is 8, rear is 12", "Front is 5, rear is 12"],
            "D",
            "Front is first (5), rear is last (12).",
        ),
    },
    "queue_applications": {
        "title": "Queue Applications",
        "objective": "Recognize problems needing first-come, first-served handling.",
        "diagram_type": "use_cases",
        "visual_description": (
            "Three icons: print queue (documents in line), call center (callers waiting), "
            "BFS (nodes expanding level by level). All show FIFO order."
        ),
        "analogy": (
            "Like a call center: first caller to dial is first to be answered."
        ),
        "worked_example": "Print jobs: job1 printed before job2 because job1 arrived first.",
        "key_takeaways": [
            "Fairness: first come, first served.",
            "BFS explores nodes in discovery order.",
            "Message buffers preserve arrival order.",
        ],
        "understanding_check": _check(
            "Why is BFS commonly implemented with a queue?",
            ["It needs last-discovered nodes first", "It explores nodes in discovery order",
             "It sorts nodes by value", "It avoids visiting nodes"],
            "B",
            "BFS visits nodes in discovery order — FIFO.",
        ),
    },
}

QUEUE_STEPBYSTEP = {
    "queue_fifo": {
        "title": "FIFO Principle",
        "what_is": (
            "A queue follows First-In, First-Out (FIFO): the earliest added element is "
            "removed first. New elements join at the rear; removals happen at the front."
        ),
        "why_needed": (
            "FIFO ensures fairness — first come, first served. Used for scheduling, buffering, "
            "and any scenario where arrival order matters."
        ),
        "how_it_works": (
            "1. Enqueue adds an element to the rear. 2. Dequeue removes the front element. "
            "3. Elements are processed in arrival order."
        ),
        "terminology": ["FIFO", "order", "first in", "first out"],
        "steps": [
            "Enqueue elements at the rear.",
            "The first enqueued is at the front.",
            "Dequeue removes the front element.",
            "Repeat in arrival order.",
        ],
        "syntax_or_algorithm": (
            "queue = []\nqueue.append('A')\nqueue.append('B')\nprint(queue.pop(0))  # dequeues 'A'"
        ),
        "worked_example": "Customers A, B, C served in order A, B, C.",
        "common_mistakes": [
            "Removing from the rear (that's stack-like).",
            "Assuming random access.",
        ],
        "complexity": "Enqueue: O(1); Dequeue: O(n) with list (shift), O(1) with deque.",
        "knowledge_check": [
            _check(
                "Which order will elements leave a queue?",
                ["Last in, first out", "First in, first out", "Random order", "Alphabetical order"],
                "B",
                "Queues remove in FIFO order.",
            ),
        ],
    },
    "queue_enqueue": {
        "title": "Enqueue",
        "what_is": (
            "Enqueue inserts a new element at the rear (back) of the queue. Existing elements "
            "keep their relative order; the front doesn't change unless the queue was empty."
        ),
        "why_needed": (
            "Adding new items to wait their turn — new customers, print jobs, messages."
        ),
        "how_it_works": (
            "1. Prepare the element. 2. Place it at the rear. 3. It becomes the new rear. "
            "4. Size grows by one."
        ),
        "terminology": ["enqueue", "insert", "rear", "add"],
        "steps": [
            "Prepare the element.",
            "Add at the rear.",
            "It becomes the new rear.",
            "Size increases by one.",
        ],
        "syntax_or_algorithm": (
            "queue = [10, 20]\nqueue.append(30)  # enqueue 30 at rear\n# queue is now [10, 20, 30]"
        ),
        "worked_example": "Enqueue 30 into [10, 20] → [10, 20, 30].",
        "common_mistakes": [
            "Adding to the front instead of rear.",
        ],
        "complexity": "O(1) with append.",
        "knowledge_check": [
            _check(
            "Starting empty, enqueue 5 then 8. Which is at the rear?",
                ["8", "5", "Both", "Neither"],
                "A",
                "8 was enqueued last, so it's at the rear.",
            ),
        ],
    },
    "queue_dequeue": {
        "title": "Dequeue",
        "what_is": (
            "Dequeue removes the front element — the one that has been waiting longest — and "
            "returns it. The next element becomes the new front."
        ),
        "why_needed": (
            "Serving items in arrival order — processing the oldest waiting item first."
        ),
        "how_it_works": (
            "1. Check queue is not empty. 2. Remove front element. 3. Return its value. "
            "4. Next element becomes front."
        ),
        "terminology": ["dequeue", "remove", "front", "return"],
        "steps": [
            "Check not empty.",
            "Remove front element.",
            "Return value.",
            "Next becomes front.",
        ],
        "syntax_or_algorithm": (
            "queue = [10, 20, 30]\nitem = queue.pop(0)  # dequeue\n# item == 10, queue is [20, 30]"
        ),
        "worked_example": "Dequeue [10, 20, 30] → returns 10, queue is [20, 30].",
        "common_mistakes": [
            "Dequeuing empty queue.",
            "Removing from rear instead of front.",
        ],
        "complexity": "O(n) with list.pop(0) due to shifting; O(1) with deque.popleft().",
        "knowledge_check": [
            _check(
            "Dequeuing from [A, B, C] returns which value?",
                ["A", "B", "C", "B and C"],
                "A",
                "A is at the front, removed first.",
            ),
        ],
    },
    "queue_front_rear": {
        "title": "Front and Rear",
        "what_is": (
            "A queue has two ends: front (where dequeue removes) and rear (where enqueue "
            "adds). Tracking both correctly maintains FIFO order."
        ),
        "why_needed": (
            "Knowing front vs rear prevents bugs — adding to the wrong end breaks FIFO order."
        ),
        "how_it_works": (
            "1. Front = queue[0] (first element). 2. Rear = queue[-1] (last element). "
            "3. Enqueue at rear; dequeue at front. 4. One element: front == rear."
        ),
        "terminology": ["front", "rear", "head", "tail"],
        "steps": [
            "Identify front (index 0).",
            "Identify rear (last index).",
            "Enqueue at rear, dequeue at front.",
            "One element: both refer to same item.",
        ],
        "syntax_or_algorithm": (
            "queue = [10, 20, 30]\nfront = queue[0]   # 10\nrear = queue[-1]   # 30"
        ),
        "worked_example": "[10, 20, 30]: front=10, rear=30.",
        "common_mistakes": [
            "Confusing front and rear.",
            "Thinking front changes on enqueue (it doesn't, unless empty).",
        ],
        "complexity": "Access front/rear: O(1).",
        "knowledge_check": [
            _check(
            "A queue has one element, 42. Which is correct?",
                ["Front is 42, rear is empty", "Rear is 42, front is empty", "Front and rear both refer to 42", "No rear"],
                "C",
                "One element is both front and rear.",
            ),
        ],
    },
    "queue_applications": {
        "title": "Queue Applications",
        "what_is": (
            "Queues are used when tasks/data must be handled in arrival order. Examples: "
            "printer queues, task scheduling, message buffers, BFS graph traversal."
        ),
        "why_needed": (
            "Fairness and ordering matter — first request should be handled first."
        ),
        "how_it_works": (
            "1. Enqueue tasks as they arrive. 2. Dequeue and process in order. 3. BFS uses "
            "queue to explore nodes level by level."
        ),
        "terminology": ["scheduling", "buffer", "BFS", "task queue"],
        "steps": [
            "Identify if FIFO ordering is needed.",
            "Enqueue incoming tasks.",
            "Dequeue and process oldest first.",
            "Use deque for efficient pops.",
        ],
        "syntax_or_algorithm": (
            "from collections import deque\npending = deque(['job1', 'job2'])\npending.append('job3')\nnext_job = pending.popleft()"
        ),
        "worked_example": "Printer: job1 before job2 (job1 arrived first).",
        "common_mistakes": [
            "Using a stack when FIFO is needed (order reversed).",
            "Using list.pop(0) in performance-critical code (O(n)).",
        ],
        "complexity": "Enqueue/dequeue: O(1) with deque.",
        "knowledge_check": [
            _check(
            "Why is BFS commonly implemented with a queue?",
                ["It needs last-discovered nodes first", "It explores nodes in discovery order",
                 "It sorts nodes by value", "It avoids visiting nodes"],
                "B",
                "BFS visits nodes in discovery order — FIFO.",
            ),
        ],
    },
}

QUEUE_DRYRUN = {
    "queue_fifo": {
        "title": "Dry Run: FIFO Enqueue/Dequeue",
        "code_example": "queue = []\nqueue.append('A')\nqueue.append('B')\nprint(queue.pop(0))  # dequeues 'A'",
        "initial_state": "Empty queue; front=None, rear=None.",
        "execution_steps": [
            "Enqueue A: queue = [A], front=A, rear=A.",
            "Enqueue B: queue = [A, B], front=A, rear=B.",
            "Dequeue: removes A (front), returns A; queue = [B], front=B, rear=B.",
        ],
        "variable_changes": [
            {"step": "enqueue B", "variable": "rear", "before": "A", "after": "B"},
            {"step": "dequeue", "variable": "front", "before": "A", "after": "B"},
        ],
        "intermediate_outputs": ["[A]", "[A, B]", "A"],
        "final_output": "A",
        "trace_table": [
            {"step": 1, "line": "queue.append('A')", "variables": "queue=[A]", "output": "enqueue A"},
            {"step": 2, "line": "queue.append('B')", "variables": "queue=[A,B]", "output": "enqueue B"},
            {"step": 3, "line": "queue.pop(0)", "variables": "removed=A", "output": "dequeue A"},
        ],
        "predict_next": _check(
            "After dequeuing A, what is the new front?",
            ["A", "B", "C", "Empty"],
            "B",
            "B was behind A, becomes front after A leaves.",
        ),
        "practice_challenge": {
            "code": "queue = []\nqueue.append(10)\nqueue.append(20)\nprint(queue.pop(0))",
            "solution": "10",
            "explanation": "First enqueued (10) is dequeued first — FIFO.",
        },
    },
    "queue_enqueue": {
        "title": "Dry Run: Enqueue Adds at Rear",
        "code_example": "queue = [10, 20]\nqueue.append(30)  # enqueue 30 at rear",
        "initial_state": "queue = [10, 20], front=10, rear=20.",
        "execution_steps": [
            "Enqueue 30: place at rear.",
            "queue = [10, 20, 30], rear=30.",
            "Front unchanged: 10.",
        ],
        "variable_changes": [
            {"step": "enqueue 30", "variable": "queue", "before": "[10,20]", "after": "[10,20,30]"},
            {"step": "enqueue 30", "variable": "rear", "before": "20", "after": "30"},
        ],
        "intermediate_outputs": ["[10, 20, 30]"],
        "final_output": "[10, 20, 30]",
        "trace_table": [
            {"step": 1, "line": "queue = [10, 20]", "variables": "front=10, rear=20", "output": "initial"},
            {"step": 2, "line": "queue.append(30)", "variables": "rear=30", "output": "enqueue 30"},
        ],
        "predict_next": _check(
            "After enqueue 5 then 8 into empty queue, what is at the rear?",
            ["5", "8", "Both", "Neither"],
            "B",
            "8 enqueued last → rear.",
        ),
        "practice_challenge": {
            "code": "queue = [1, 2]\nqueue.append(3)\nprint(queue[-1])",
            "solution": "3",
            "explanation": "3 enqueued last → rear.",
        },
    },
    "queue_dequeue": {
        "title": "Dry Run: Dequeue Removes from Front",
        "code_example": "queue = [10, 20, 30]\nitem = queue.pop(0)  # dequeue from front",
        "initial_state": "queue = [10, 20, 30], front=10, rear=30.",
        "execution_steps": [
            "Identify front: 10.",
            "Remove 10 from front.",
            "Return 10.",
            "queue = [20, 30], front=20.",
        ],
        "variable_changes": [
            {"step": "dequeue", "variable": "queue", "before": "[10,20,30]", "after": "[20,30]"},
            {"step": "dequeue", "variable": "front", "before": "10", "after": "20"},
            {"step": "dequeue", "variable": "item", "before": "unassigned", "after": "10"},
        ],
        "intermediate_outputs": ["10"],
        "final_output": "item = 10, queue = [20, 30]",
        "trace_table": [
            {"step": 1, "line": "queue = [10, 20, 30]", "variables": "front=10", "output": "initial"},
            {"step": 2, "line": "item = queue.pop(0)", "variables": "item=10, front=20", "output": "dequeue 10"},
        ],
        "predict_next": _check(
            "After dequeuing [4, 7, 9], what is the new front?",
            ["4", "7", "9", "Empty"],
            "B",
            "7 was behind 4, becomes front.",
        ),
        "practice_challenge": {
            "code": "queue = [4, 7, 9]\nprint(queue.pop(0), queue.pop(0))",
            "solution": "4 7",
            "explanation": "Dequeue returns 4 then 7 — FIFO order.",
        },
    },
    "queue_front_rear": {
        "title": "Dry Run: Front and Rear",
        "code_example": "queue = [10, 20, 30]\nfront = queue[0]   # 10\nrear = queue[-1]   # 30",
        "initial_state": "queue = [10, 20, 30].",
        "execution_steps": [
            "front = queue[0] = 10.",
            "rear = queue[-1] = 30.",
            "Front=10, rear=30 — different positions.",
        ],
        "variable_changes": [
            {"step": "front assignment", "variable": "front", "before": "unassigned", "after": "10"},
            {"step": "rear assignment", "variable": "rear", "before": "unassigned", "after": "30"},
        ],
        "intermediate_outputs": ["front=10", "rear=30"],
        "final_output": "front=10, rear=30",
        "trace_table": [
            {"step": 1, "line": "queue = [10, 20, 30]", "variables": "length=3", "output": "initial"},
            {"step": 2, "line": "front = queue[0]", "variables": "front=10", "output": "front identified"},
            {"step": 3, "line": "rear = queue[-1]", "variables": "rear=30", "output": "rear identified"},
        ],
        "predict_next": _check(
            "A queue has one element, 42. What are front and rear?",
            ["Front is 42, rear is empty", "Rear is 42, front is empty", "Front and rear both refer to 42", "No rear"],
            "C",
            "One element is both front and rear.",
        ),
        "practice_challenge": {
            "code": "queue = [5, 8, 12]\nprint(queue[0], queue[-1])",
            "solution": "5 12",
            "explanation": "queue[0]=5 (front), queue[-1]=12 (rear).",
        },
    },
    "queue_applications": {
        "title": "Dry Run: Print Queue Processing",
        "code_example": "from collections import deque\npending = deque(['job1', 'job2'])\npending.append('job3')\nnext_job = pending.popleft()",
        "initial_state": "print queue = [job1, job2].",
        "execution_steps": [
            "job1 enqueued first (front), job2 behind it.",
            "Enqueue job3: queue = [job1, job2, job3].",
            "popleft(): removes job1 (front), returns job1.",
            "queue = [job2, job3] — job2 printed next.",
        ],
        "variable_changes": [
            {"step": "append job3", "variable": "queue", "before": "['job1','job2']", "after": "['job1','job2','job3']"},
            {"step": "popleft", "variable": "queue", "before": "['job1','job2','job3']", "after": "['job2','job3']"},
        ],
        "intermediate_outputs": ["['job1','job2']", "['job1','job2','job3']", "'job1'"],
        "final_output": "next_job = 'job1'",
        "trace_table": [
            {"step": 1, "line": "pending = deque(['job1', 'job2'])", "variables": "front=job1", "output": "initial queue"},
            {"step": 2, "line": "pending.append('job3')", "variables": "rear=job3", "output": "enqueue job3"},
            {"step": 3, "line": "next_job = pending.popleft()", "variables": "next_job=job1", "output": "dequeue job1"},
        ],
        "predict_next": _check(
            "After dequeuing job1, what is printed next?",
            ["job1", "job2", "job3", "Nothing"],
            "B",
            "job2 is now at the front.",
        ),
        "practice_challenge": {
            "code": "from collections import deque\nq = deque(['caller1', 'caller2'])\nq.append('caller3')\nprint(q.popleft())",
            "solution": "caller1",
            "explanation": "First caller is answered first — FIFO.",
        },
    },
}

# ===========================================================================
# TOPIC: searching_sorting
# ===========================================================================

SEARCH_SORT_VISUAL = {
    "ss_linear": {
        "title": "Linear Search — Step by Step Scan",
        "objective": "See how linear search checks each element until the target is found.",
        "diagram_type": "search_scan",
        "visual_description": (
            "Array [4, 2, 7, 1] shown with target 7. A cursor moves left to right: checks 4 "
            "(no), 2 (no), 7 (found!) at index 2. Arrow stops at the match."
        ),
        "analogy": (
            "Like looking through a drawer of socks one by one until you find the matching pair."
        ),
        "worked_example": "Search 7 in [4, 2, 7, 1]: checks 4, 2, then 7 → returns index 2.",
        "key_takeaways": [
            "Checks elements one by one from start.",
            "Works on sorted or unsorted arrays.",
            "Returns -1 if target not found.",
        ],
        "understanding_check": _check(
            "How does linear search find a target?",
            ["By jumping to middle first", "By checking each element in order", "By sorting first", "By swapping adjacent"],
            "B",
            "Linear search scans elements sequentially.",
        ),
    },
    "ss_binary": {
        "title": "Binary Search — Halving the Range",
        "objective": "See how binary search repeatedly halves the search range on sorted data.",
        "diagram_type": "binary_halve",
        "visual_description": (
            "Sorted array [1, 3, 5, 7, 9] shown. Target 7: check middle 5 (too small), "
            "discard left half; check right half middle 7 (found!). Arrows show halving."
        ),
        "analogy": (
            "Like looking up a word in a dictionary: open to the middle, decide which half, "
            "repeat — you never check pages that can't contain the word."
        ),
        "worked_example": "[1, 3, 5, 7, 9], search 7: check 5, go right, find 7.",
        "key_takeaways": [
            "Requires sorted input.",
            "Compares target with middle element.",
            "Discards half the range each step.",
        ],
        "understanding_check": _check(
            "What must be true before binary search?",
            ["List must be sorted", "Only even numbers", "List must be unsorted", "Must have duplicates"],
            "A",
            "Binary search relies on order — input must be sorted.",
        ),
    },
    "ss_bubble": {
        "title": "Bubble Sort — Bubbling Largest to End",
        "objective": "See how bubble sort swaps adjacent pairs, moving largest to the end.",
        "diagram_type": "bubble_swap",
        "visual_description": (
            "Array [3, 1, 2] shown. Pass 1: compare 3,1 → swap → [1, 3, 2]; compare 3,2 → "
            "swap → [1, 2, 3]. 3 'bubbles' to the end. Arrows show each swap."
        ),
        "analogy": (
            "Like bubbles rising in water: the largest element bubbles up to its correct "
            "position at the end each pass."
        ),
        "worked_example": "Pass 1 on [3, 1, 2] swaps 3,1 then 3,2 → [1, 2, 3].",
        "key_takeaways": [
            "Compares adjacent pairs.",
            "Swaps when left > right.",
            "After each pass, largest unsorted is at the end.",
        ],
        "understanding_check": _check(
            "What does bubble sort do during each pass?",
            ["Checks middle only", "Selects minimum", "Splits into halves", "Compares adjacent and swaps if out of order"],
            "D",
            "Bubble sort compares adjacent pairs and swaps when out of order.",
        ),
    },
    "ss_selection": {
        "title": "Selection Sort — Pick Minimum, Place at Front",
        "objective": "See how selection sort finds the minimum and swaps it into position.",
        "diagram_type": "selection_min",
        "visual_description": (
            "Array [4, 2, 3, 1] shown. Pass 1: scan all, find minimum 1, swap with index 0 → "
            "[1, 2, 3, 4]. Boundary moves right; sorted portion grows on the left."
        ),
        "analogy": (
            "Like organizing books by height: find the shortest, put it on the left, then find "
            "the next shortest among the rest."
        ),
        "worked_example": "[4, 2, 3, 1] pass 1 selects minimum 1 → swap → [1, 2, 3, 4].",
        "key_takeaways": [
            "Finds minimum in unsorted portion.",
            "Swaps it into the sorted boundary position.",
            "One swap per pass.",
        ],
        "understanding_check": _check(
            "What does selection sort select in each pass?",
            ["Middle element", "First adjacent pair", "Minimum in unsorted portion", "Random element"],
            "C",
            "Selection sort finds the minimum in the unsorted portion.",
        ),
    },
    "ss_complexity": {
        "title": "Complexity Comparison",
        "objective": "Compare O(n), O(log n), and O(n^2) growth visually.",
        "diagram_type": "growth_curve",
        "visual_description": (
            "Three curves on a graph: O(1) flat line, O(log n) slow curve, O(n) straight "
            "line, O(n^2) steep curve. Shows how steps grow with n."
        ),
        "analogy": (
            "O(n) is like walking n steps; O(n^2) is like walking n steps for each of n items."
        ),
        "worked_example": "n=16: linear 16 checks, binary 4 checks, bubble ~256 comparisons.",
        "key_takeaways": [
            "Linear search: O(n) worst case.",
            "Binary search: O(log n) on sorted data.",
            "Bubble/selection sort: O(n^2).",
        ],
        "understanding_check": _check(
            "Which has better worst-case on a sorted list?",
            ["Binary search, O(log n)", "Linear search, O(log n)", "Binary search, O(n^2)", "Linear search, O(1)"],
            "A",
            "Binary search O(log n) is better than linear O(n).",
        ),
    },
}

SEARCH_SORT_STEPBYSTEP = {
    "ss_linear": {
        "title": "Linear Search",
        "what_is": (
            "Linear search examines each element in order, comparing it with the target. It "
            "works on sorted and unsorted lists. Stops when found, or returns -1 after all."
        ),
        "why_needed": (
            "Simple and works on any array — useful when data is unsorted or the list is small."
        ),
        "how_it_works": (
            "1. Start at index 0. 2. Compare current element with target. 3. If match, return "
            "index. 4. Otherwise move to next. 5. If end reached, return -1."
        ),
        "terminology": ["sequential", "target", "unsorted", "scan"],
        "steps": [
            "Start at the first element.",
            "Compare with target.",
            "Return index if match.",
            "Return -1 if no match after all.",
        ],
        "syntax_or_algorithm": (
            "def linear_search(arr, target):\n    for i, value in enumerate(arr):\n        if value == target:\n            return i\n    return -1"
        ),
        "worked_example": "Search 7 in [4, 2, 7, 1]: checks 4, 2, finds 7 at index 2.",
        "common_mistakes": [
            "Returning 0 instead of -1 when not found.",
            "Assuming the array is sorted.",
        ],
        "complexity": "Worst case O(n); best case O(1).",
        "knowledge_check": [
            _check(
            "When does linear search stop early?",
                ["Only after checking every element", "At the middle", "When it finds the target", "When sorted"],
                "C",
                "It stops as soon as it finds the target.",
            ),
        ],
    },
    "ss_binary": {
        "title": "Binary Search",
        "what_is": (
            "Binary search finds a target in a sorted list by repeatedly halving the search "
            "range. Compare with middle; if equal return; if smaller search left half; if "
            "larger search right half."
        ),
        "why_needed": (
            "Much faster than linear search on large sorted data — O(log n) vs O(n)."
        ),
        "how_it_works": (
            "1. Set lo=0, hi=len-1. 2. While lo<=hi: mid=(lo+hi)//2. 3. If arr[mid]==target "
            "return mid. 4. If arr[mid]<target: lo=mid+1. 5. Else: hi=mid-1. 6. Return -1."
        ),
        "terminology": ["sorted", "midpoint", "halve", "search range"],
        "steps": [
            "Ensure list is sorted.",
            "Compare target with middle.",
            "Discard half that can't contain target.",
            "Repeat on remaining half.",
        ],
        "syntax_or_algorithm": (
            "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target: return mid\n        if arr[mid] < target: lo = mid + 1\n        else: hi = mid - 1\n    return -1"
        ),
        "worked_example": "[1,3,5,7,9] search 7: check 5, go right, find 7.",
        "common_mistakes": [
            "Using on unsorted data.",
            "Infinite loop if lo/hi not updated correctly.",
        ],
        "complexity": "O(log n) — halves range each step.",
        "knowledge_check": [
            _check(
            "If target is larger than middle in binary search, what happens?",
                ["Restart from first", "Search left half", "Swap middle", "Search right half"],
                "D",
                "Larger values are in the right half of a sorted list.",
            ),
        ],
    },
    "ss_bubble": {
        "title": "Bubble Sort",
        "what_is": (
            "Bubble sort makes repeated passes. Each pass compares adjacent pairs and swaps "
            "when out of order. After each pass, the next largest value moves to the end."
        ),
        "why_needed": (
            "Simple to understand and implement — good for educational purposes and small lists."
        ),
        "how_it_works": (
            "1. For each pass i, compare arr[j] and arr[j+1] for j from 0 to n-i-2. "
            "2. Swap if arr[j] > arr[j+1]. 3. Stop when a pass makes no swaps."
        ),
        "terminology": ["adjacent", "swap", "pass", "sorted end"],
        "steps": [
            "Compare adjacent pairs.",
            "Swap if left > right.",
            "After each pass, largest unsorted is at end.",
            "Repeat until no swaps.",
        ],
        "syntax_or_algorithm": (
            "def bubble_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        for j in range(n - i - 1):\n            if arr[j] > arr[j + 1]:\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]"
        ),
        "worked_example": "Pass 1 on [3,1,2]: swap 3,1 → [1,3,2]; swap 3,2 → [1,2,3].",
        "common_mistakes": [
            "Not reducing the inner loop range (redundant comparisons).",
            "Forgetting the early-exit (no swaps = sorted).",
        ],
        "complexity": "O(n^2) worst/average; O(n) best (already sorted with early exit).",
        "knowledge_check": [
            _check(
            "After one bubble sort pass, where is the largest unsorted element?",
                ["Always at index 0", "In correct position at end", "In the middle", "Removed"],
                "B",
                "Each pass bubbles the largest to the end.",
            ),
        ],
    },
    "ss_selection": {
        "title": "Selection Sort",
        "what_is": (
            "Selection sort divides the list into sorted and unsorted portions. Each pass "
            "finds the minimum in the unsorted portion and swaps it into the sorted boundary."
        ),
        "why_needed": (
            "Simple, makes only one swap per pass — useful when writes are expensive."
        ),
        "how_it_works": (
            "1. For i from 0 to n-1: find min index in arr[i..n-1]. 2. Swap arr[i] with arr[min]. "
            "3. Sorted boundary moves right by one."
        ),
        "terminology": ["minimum", "unsorted portion", "swap", "position"],
        "steps": [
            "Scan unsorted portion for minimum.",
            "Swap minimum into current position.",
            "Move sorted boundary forward.",
            "Repeat until sorted.",
        ],
        "syntax_or_algorithm": (
            "def selection_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        min_i = i\n        for j in range(i + 1, n):\n            if arr[j] < arr[min_i]:\n                min_i = j\n        arr[i], arr[min_i] = arr[min_i], arr[i]"
        ),
        "worked_example": "[4,2,3,1] pass 1 selects minimum 1 → swap → [1,2,3,4].",
        "common_mistakes": [
            "Searching only part of unsorted portion.",
            "Swapping even when minimum is already in place.",
        ],
        "complexity": "O(n^2) all cases; O(n) swaps (one per pass).",
        "knowledge_check": [
            _check(
            "Where is the selected minimum placed in selection sort?",
                ["Separate list", "At the end always", "At middle", "At current sorted position"],
                "D",
                "Swapped into the current front of the unsorted portion.",
            ),
        ],
    },
    "ss_complexity": {
        "title": "Time Complexity Comparison",
        "what_is": (
            "Time complexity expresses how runtime grows with input size n. Common classes: "
            "O(1) constant, O(log n) logarithmic, O(n) linear, O(n^2) quadratic."
        ),
        "why_needed": (
            "Helps predict performance and choose the right algorithm for the data size."
        ),
        "how_it_works": (
            "1. Count basic operations in worst case. 2. Express as function of n. 3. Keep "
            "fastest-growing term. 4. Compare algorithms."
        ),
        "terminology": ["time complexity", "best case", "worst case", "O(n)", "O(log n)"],
        "steps": [
            "Identify what n represents.",
            "Count worst-case operations.",
            "Drop constants and lower-order terms.",
            "Classify as O(1), O(log n), O(n), O(n^2).",
        ],
        "syntax_or_algorithm": (
            "# Growth comparison (rough steps)\n# n=16: linear 16, binary 4, bubble ~256"
        ),
        "worked_example": "n=1000 sorted: binary ~10 checks, linear up to 1000.",
        "common_mistakes": [
            "Thinking O(1) means exactly one operation.",
            "Using binary search on unsorted data.",
        ],
        "complexity": "Linear O(n); Binary O(log n); Bubble/Selection O(n^2).",
        "knowledge_check": [
            _check(
            "For n=8, which needs fewer worst-case comparisons: linear or binary?",
                ["Linear", "Binary", "Same", "Neither"],
                "B",
                "Binary O(log 8)=3 vs linear O(8)=8.",
            ),
        ],
    },
}

SEARCH_SORT_DRYRUN = {
    "ss_linear": {
        "title": "Dry Run: Linear Search",
        "code_example": "def linear_search(arr, target):\n    for i, value in enumerate(arr):\n        if value == target:\n            return i\n    return -1\n\nprint(linear_search([4, 2, 7, 1], 7))",
        "initial_state": "arr=[4,2,7,1]; target=7; i=0.",
        "execution_steps": [
            "i=0, v=4: 4==7? No.",
            "i=1, v=2: 2==7? No.",
            "i=2, v=7: 7==7? Yes → return 2.",
            "print(2).",
        ],
        "variable_changes": [
            {"step": "i=2", "variable": "v", "before": "2", "after": "7"},
            {"step": "match", "variable": "result", "before": "searching", "after": "2"},
        ],
        "intermediate_outputs": ["No (4)", "No (2)", "Found 7 → return 2"],
        "final_output": "2",
        "trace_table": [
            {"step": 1, "line": "i=0, v=4", "variables": "4==7? No", "output": "continue"},
            {"step": 2, "line": "i=1, v=2", "variables": "2==7? No", "output": "continue"},
            {"step": 3, "line": "i=2, v=7", "variables": "7==7? Yes", "output": "return 2"},
        ],
        "predict_next": _check(
            "Searching for 1 in [4, 2, 7, 1], which index is returned?",
            ["0", "1", "2", "3"],
            "D",
            "1 is at index 3 (4th element checked last).",
        ),
        "practice_challenge": {
            "code": "def linear_search(arr, target):\n    for i, v in enumerate(arr):\n        if v == target:\n            return i\n    return -1\n\nprint(linear_search([10, 20, 30], 20))",
            "solution": "1",
            "explanation": "20 is at index 1.",
        },
    },
    "ss_binary": {
        "title": "Dry Run: Binary Search",
        "code_example": "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        if arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1\n\nprint(binary_search([1, 3, 5, 7, 9], 7))",
        "initial_state": "arr=[1,3,5,7,9]; target=7; lo=0; hi=4.",
        "execution_steps": [
            "lo=0, hi=4: mid=2, arr[2]=5. 5<7 → lo=3.",
            "lo=3, hi=4: mid=3, arr[3]=7. 7==7 → return 3.",
            "print(3).",
        ],
        "variable_changes": [
            {"step": "step 1", "variable": "lo", "before": "0", "after": "3"},
            {"step": "step 1", "variable": "mid", "before": "2", "after": "3"},
        ],
        "intermediate_outputs": ["check 5 (too small)", "go right", "check 7 → found"],
        "final_output": "3",
        "trace_table": [
            {"step": 1, "line": "mid=2, arr[2]=5", "variables": "5<7, lo=3", "output": "search right"},
            {"step": 2, "line": "mid=3, arr[3]=7", "variables": "7==7", "output": "return 3"},
        ],
        "predict_next": _check(
            "For [2,4,6,8,10] searching 8, which middle is checked first?",
            ["10 at index 4", "8 at index 3", "2 at index 0", "6 at index 2"],
            "D",
            "lo=0, hi=4 → mid=2, arr[2]=6.",
        ),
        "practice_challenge": {
            "code": "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target: return mid\n        if arr[mid] < target: lo = mid + 1\n        else: hi = mid - 1\n    return -1\n\nprint(binary_search([10, 20, 30, 40, 50], 40))",
            "solution": "3",
            "explanation": "mid=2 (30<40, lo=3), mid=3 (40==40, return 3).",
        },
    },
    "ss_bubble": {
        "title": "Dry Run: Bubble Sort One Pass",
        "code_example": "def bubble_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        for j in range(n - i - 1):\n            if arr[j] > arr[j + 1]:\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]\n\narr = [3, 1, 2]\nbubble_sort(arr)",
        "initial_state": "arr = [3, 1, 2].",
        "execution_steps": [
            "Pass 1, j=0: compare 3,1 → 3>1 swap → [1, 3, 2].",
            "Pass 1, j=1: compare 3,2 → 3>2 swap → [1, 2, 3].",
            "3 is now at end (correct position).",
        ],
        "variable_changes": [
            {"step": "j=0", "variable": "arr", "before": "[3,1,2]", "after": "[1,3,2]"},
            {"step": "j=1", "variable": "arr", "before": "[1,3,2]", "after": "[1,2,3]"},
        ],
        "intermediate_outputs": ["[1, 3, 2]", "[1, 2, 3]"],
        "final_output": "[1, 2, 3]",
        "trace_table": [
            {"step": 1, "line": "compare arr[0],arr[1]: 3,1", "variables": "swap → [1,3,2]", "output": "swap"},
            {"step": 2, "line": "compare arr[1],arr[2]: 3,2", "variables": "swap → [1,2,3]", "output": "swap"},
        ],
        "predict_next": _check(
            "After one pass on [5, 2, 4, 1], where is 5?",
            ["Index 0", "Index 1", "Index 2", "Index 3 (end)"],
            "D",
            "5 bubbles to the end after one pass.",
        ),
        "practice_challenge": {
            "code": "arr = [3, 1, 2]\n# one bubble sort pass\nfor j in range(2):\n    if arr[j] > arr[j+1]:\n        arr[j], arr[j+1] = arr[j+1], arr[j]\nprint(arr)",
            "solution": "[1, 2, 3]",
            "explanation": "Pass swaps 3,1 then 3,2 → [1,2,3].",
        },
    },
    "ss_selection": {
        "title": "Dry Run: Selection Sort One Pass",
        "code_example": "def selection_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        min_i = i\n        for j in range(i + 1, n):\n            if arr[j] < arr[min_i]:\n                min_i = j\n        arr[i], arr[min_i] = arr[min_i], arr[i]\n\narr = [4, 2, 3, 1]\nselection_sort(arr)",
        "initial_state": "arr = [4, 2, 3, 1].",
        "execution_steps": [
            "Pass 1, i=0: scan [4,2,3,1], min=1 at index 3. Swap arr[0],arr[3] → [1, 2, 3, 4].",
            "Array is now sorted.",
        ],
        "variable_changes": [
            {"step": "pass 1", "variable": "min_i", "before": "0", "after": "3"},
            {"step": "pass 1", "variable": "arr", "before": "[4,2,3,1]", "after": "[1,2,3,4]"},
        ],
        "intermediate_outputs": ["[1, 2, 3, 4]"],
        "final_output": "[1, 2, 3, 4]",
        "trace_table": [
            {"step": 1, "line": "i=0, scan unsorted", "variables": "min value=1 at index 3", "output": "find min"},
            {"step": 2, "line": "swap arr[0],arr[3]", "variables": "arr=[1,2,3,4]", "output": "place min"},
        ],
        "predict_next": _check(
            "For [7, 3, 5, 2], what is the minimum selected in pass 1?",
            ["7", "3", "5", "2"],
            "D",
            "2 is the smallest value.",
        ),
        "practice_challenge": {
            "code": "arr = [4, 2, 3, 1]\n# pass 1 only\ni = 0\nmin_i = i\nfor j in range(i + 1, len(arr)):\n    if arr[j] < arr[min_i]:\n        min_i = j\narr[i], arr[min_i] = arr[min_i], arr[i]\nprint(arr)",
            "solution": "[1, 2, 3, 4]",
            "explanation": "Pass 1 finds min=1, swaps with index 0 → sorted.",
        },
    },
    "ss_complexity": {
        "title": "Dry Run: Counting Operations",
        "code_example": "# Growth comparison (rough steps)\n# n=16: linear 16, binary 4, bubble ~256",
        "initial_state": "n = 16 elements.",
        "execution_steps": [
            "Linear search worst case: check all 16 → 16 comparisons.",
            "Binary search: check middle, halve → 8, 4, 2, 1 → 4 comparisons.",
            "Bubble sort: ~n×n/2 ≈ 16×8 ≈ 128 comparisons (order n^2).",
        ],
        "variable_changes": [
            {"step": "linear", "variable": "comparisons", "before": "0", "after": "16"},
            {"step": "binary", "variable": "comparisons", "before": "0", "after": "4"},
        ],
        "intermediate_outputs": ["linear: 16", "binary: 4", "bubble: ~128"],
        "final_output": "Binary needs far fewer comparisons on sorted data.",
        "trace_table": [
            {"step": 1, "line": "linear search n=16", "variables": "worst case=16", "output": "O(n)"},
            {"step": 2, "line": "binary search n=16", "variables": "worst case=4", "output": "O(log n)"},
            {"step": 3, "line": "bubble sort n=16", "variables": "worst case~128", "output": "O(n^2)"},
        ],
        "predict_next": _check(
            "If n doubles to 32, how many binary search comparisons?",
            ["8", "4", "16", "32"],
            "A",
            "log2(32) = 5, but approximately doubles from 4 → ~5-6 (about 5).",
        ),
        "practice_challenge": {
            "code": "n = 1000\n# linear worst case: n checks\n# binary worst case: log2(n) ≈ 10 checks",
            "solution": "Linear: 1000 checks; Binary: ~10 checks.",
            "explanation": "For sorted data, binary search needs ~log2(1000)≈10 checks vs 1000 for linear.",
        },
    },
}

# ===========================================================================
# Master registry
# ===========================================================================

LEARNING_CONTENT = {
    "recursion": {
        "concept": RECURSION_VISUAL,
        "example": RECURSION_STEPBYSTEP,
        "practice": RECURSION_DRYRUN,
    },
    "arrays": {
        "concept": ARRAYS_VISUAL,
        "example": ARRAYS_STEPBYSTEP,
        "practice": ARRAYS_DRYRUN,
    },
    "linked_lists": {
        "concept": LINKED_VISUAL,
        "example": LINKED_STEPBYSTEP,
        "practice": LINKED_DRYRUN,
    },
    "stacks": {
        "concept": STACK_VISUAL,
        "example": STACK_STEPBYSTEP,
        "practice": STACK_DRYRUN,
    },
    "queues": {
        "concept": QUEUE_VISUAL,
        "example": QUEUE_STEPBYSTEP,
        "practice": QUEUE_DRYRUN,
    },
    "searching_sorting": {
        "concept": SEARCH_SORT_VISUAL,
        "example": SEARCH_SORT_STEPBYSTEP,
        "practice": SEARCH_SORT_DRYRUN,
    },
}


def get_approach_content(topic, approach, concept_key):
    """Return rich content dict for topic+approach+concept, or None if missing."""
    topic_data = LEARNING_CONTENT.get(topic)
    if not topic_data:
        return None
    approach_data = topic_data.get(approach)
    if not approach_data:
        return None
    return approach_data.get(concept_key)


def get_diagram_type(topic, approach, concept_key):
    """Return the diagram type string for a concept, or None."""
    content = get_approach_content(topic, approach, concept_key)
    if not content:
        return None
    return content.get("diagram_type")
