"""
COGNITARA adaptive learning engine.

This is a deterministic, rule-based engine. It does not use machine learning,
deep learning or generative AI. Every decision is traceable to a rule that is
documented in this module and in README.md.

All topics share one registry and one set of rules. Recursion keeps its original
question IDs and concept keys so existing attempts and clients continue to work.
"""

from __future__ import annotations

PROFICIENCY_THRESHOLD = 0.70
MAX_NAME_LENGTH = 60
VALID_KEYS = ("A", "B", "C", "D")
DEFAULT_TOPIC = "recursion"


class ValidationError(ValueError):
    """Raised when client input cannot be evaluated safely."""


def _question(qid, category, question, options, answer, explanation, difficulty):
    return {
        "id": qid,
        "category": category,
        "question": question,
        "options": [{"key": key, "text": text} for key, text in options],
        "answer": answer,
        "explanation": explanation,
        "difficulty": difficulty,
    }


# ---------------------------------------------------------------------------
# Topic 1: Recursion (original implementation, preserved)
# ---------------------------------------------------------------------------

CONCEPTS = {
    "fundamentals": {
        "name": "Recursion Fundamentals",
        "short": "Fundamentals",
        "summary": "Knowing that recursion solves a problem by calling the same function on a smaller version of that problem.",
        "key_terms": ["self-call", "subproblem", "recursive step"],
        "explanation": (
            "A recursive function has two parts: a stopping condition (base case) and a "
            "recursive step that calls the same function with a smaller input. The recursive "
            "step must move the input towards the base case, otherwise the calls never stop."
        ),
        "example_code": "def factorial(n):\n    if n == 0:          # base case\n        return 1\n    return n * factorial(n - 1)  # recursive step",
        "example_text": "factorial(4) = 4 × factorial(3), which keeps reducing the input until factorial(0).",
        "practice": "Read a small recursive function and circle the line that calls the function itself.",
        "checklist": [
            "Can I point to the base case?",
            "Can I point to the recursive call?",
            "Does the input get smaller on every call?",
        ],
    },
    "base_case": {
        "name": "Base Case Understanding",
        "short": "Base Cases",
        "summary": "Recognising the condition that stops recursion and why it must be reachable.",
        "key_terms": ["stopping condition", "termination", "stack overflow"],
        "explanation": (
            "The base case is the simplest instance of the problem, answered directly without "
            "another recursive call. Every chain of recursive calls must reach a base case. If "
            "the base case is missing or unreachable, the program keeps calling itself until "
            "the call stack is exhausted (a stack overflow)."
        ),
        "example_code": "def countdown(n):\n    if n <= 0:      # reachable base case\n        print('Done')\n        return\n    print(n)\n    countdown(n - 1)",
        "example_text": "For factorial the base case is factorial(0) = 1; for countdown it is n <= 0.",
        "practice": "Write the stopping condition for a function that sums numbers from n down to 1.",
        "checklist": [
            "What is the simplest input?",
            "What value is returned without recursing?",
            "Is the base case guaranteed to be reached?",
        ],
    },
    "tracing": {
        "name": "Recursive Call Tracing",
        "short": "Tracing",
        "summary": "Following the order of calls and the values returned by each level.",
        "key_terms": ["dry run", "return value", "unwinding"],
        "explanation": (
            "Tracing means writing each call and its result in order. First the calls descend "
            "towards the base case; then the results travel back up (unwinding). Keeping a small "
            "table of 'call → returned value' prevents most tracing mistakes."
        ),
        "example_code": "factorial(3)\n= 3 * factorial(2)\n= 3 * (2 * factorial(1))\n= 3 * (2 * (1 * factorial(0)))\n= 3 * (2 * (1 * 1)) = 6",
        "example_text": "The calls go 3 → 2 → 1 → 0, then the values return 1 → 1 → 2 → 6.",
        "practice": "Dry-run sum(3), writing one line for each call and one line for each return.",
        "checklist": [
            "Did I write every call in order?",
            "Did I start unwinding from the base case?",
            "Did I carry each returned value to the caller?",
        ],
    },
    "call_stack": {
        "name": "Call Stack Understanding",
        "short": "Call Stack",
        "summary": "Understanding that waiting calls stay active in memory until they return.",
        "key_terms": ["stack frame", "push", "pop", "memory"],
        "explanation": (
            "Each function call creates a stack frame containing its local variables and the "
            "point where it paused. A recursive call pushes a new frame on top. When a call "
            "returns, its frame is popped and control resumes in the frame below it."
        ),
        "example_code": "factorial(3)  -> waits for factorial(2)\n  factorial(2) -> waits for factorial(1)\n    factorial(1) -> waits for factorial(0)\n      factorial(0) -> returns 1   (first pop)",
        "example_text": "In factorial(3), factorial(0) reaches the base case first and returns first.",
        "practice": "Draw four stack frames for factorial(3) and number the order in which they are removed.",
        "checklist": [
            "Which call is on top of the stack?",
            "Which call returns first?",
            "What happens to a frame when its call returns?",
        ],
    },
}

CATEGORY_NAMES = {key: value["name"] for key, value in CONCEPTS.items()}

DIAGNOSTIC_QUESTIONS = [
    _question("d1", "fundamentals", "What is recursion in programming?",
              [("A", "A function calling itself"), ("B", "A function calling only another program"),
               ("C", "A loop that never ends"), ("D", "A variable storing multiple values")],
              "A", "Recursion occurs when a function calls itself to solve a smaller version of a problem.", 1),
    _question("d2", "fundamentals", "Which problem is commonly solved using recursion?",
              [("A", "Finding factorial"), ("B", "Declaring a variable"),
               ("C", "Printing a fixed message"), ("D", "Naming a file")],
              "A", "Factorial is a classic recursive problem because n! = n × (n-1)!.", 1),
    _question("d3", "base_case", "Why is a base case necessary?",
              [("A", "To increase memory usage"), ("B", "To stop recursive calls"),
               ("C", "To create more functions"), ("D", "To repeat forever")],
              "B", "The base case stops recursion and prevents infinite calls.", 1),
    _question("d4", "base_case", "What is the base case of factorial?",
              [("A", "factorial(0) = 1"), ("B", "factorial(n) = n * n"),
               ("C", "factorial(5) = 100"), ("D", "factorial(n) = n + 1")],
              "A", "Factorial uses 0! = 1 as its standard base case.", 2),
    _question("d5", "tracing", "If factorial(3) = 3 * factorial(2), what happens next?",
              [("A", "factorial(2) = 2 * factorial(1)"), ("B", "factorial(3) = 100"),
               ("C", "The program stops immediately"), ("D", "factorial(2) = 0")],
              "A", "The recursive call continues with the smaller input 2.", 2),
    _question("d6", "tracing", "What is the value of factorial(3)?",
              [("A", "3"), ("B", "6"), ("C", "9"), ("D", "12")],
              "B", "3! = 3 × 2 × 1 = 6.", 3),
    _question("d7", "call_stack", "What happens to a recursive call while it waits for another call to finish?",
              [("A", "It is stored in the call stack"), ("B", "It is automatically deleted"),
               ("C", "It becomes a variable"), ("D", "It stops the operating system")],
              "A", "Function calls are maintained in the call stack until they return.", 2),
    _question("d8", "call_stack", "In factorial(3), which call reaches the base case first?",
              [("A", "factorial(3)"), ("B", "factorial(2)"),
               ("C", "factorial(1)"), ("D", "factorial(0)")],
              "D", "The calls proceed from 3 to 2 to 1 to 0.", 3),
]

PRACTICE_QUESTIONS = [
    _question("p1", "fundamentals", "Which statement correctly describes a recursive function?",
              [("A", "It calls itself"), ("B", "It cannot return values"),
               ("C", "It must contain two loops"), ("D", "It cannot have parameters")],
              "A", "A recursive function calls itself.", 1),
    _question("p2", "fundamentals", "What is a recursive solution generally based on?",
              [("A", "A smaller version of the same problem"), ("B", "Random values"),
               ("C", "Only global variables"), ("D", "A database connection")],
              "A", "Recursion reduces a problem into smaller subproblems.", 2),
    _question("p3", "base_case", "What can happen if recursion has no reachable base case?",
              [("A", "It may continue until a stack overflow"), ("B", "It always returns zero"),
               ("C", "It becomes a loop automatically"), ("D", "It creates a new computer")],
              "A", "Without a reachable stopping condition, recursive calls can exhaust the call stack.", 2),
    _question("p4", "base_case", "Which is a suitable base case for a countdown function?",
              [("A", "if n == 0: stop"), ("B", "if n > 0: call forever"),
               ("C", "if n == 100: multiply"), ("D", "if n < 0: increase n forever")],
              "A", "A countdown can stop when n reaches zero.", 1),
    _question("p5", "tracing", "If sum(3) = 3 + sum(2), and sum(2) = 2 + sum(1), what is added next?",
              [("A", "1 + sum(0)"), ("B", "3 + sum(3)"),
               ("C", "2 + sum(3)"), ("D", "0 + sum(3)")],
              "A", "The next recursive call reduces the input to 1.", 2),
    _question("p6", "tracing", "What is the result of 2 * factorial(2)?",
              [("A", "2"), ("B", "4"), ("C", "6"), ("D", "8")],
              "B", "factorial(2) = 2, so 2 × 2 = 4.", 3),
    _question("p7", "call_stack", "When does a recursive function call get removed from the call stack?",
              [("A", "When that function call returns"), ("B", "When the computer starts"),
               ("C", "Before execution"), ("D", "Only after restarting")],
              "A", "A function call is removed from the active call stack when it returns.", 1),
    _question("p8", "call_stack", "For factorial(2), what is the order of calls?",
              [("A", "2, 1, 0"), ("B", "0, 2, 1"),
               ("C", "1, 0, 2"), ("D", "2, 0, 1")],
              "A", "The calls descend from factorial(2) to factorial(1) to factorial(0).", 3),
]


# ---------------------------------------------------------------------------
# Topic 2: Arrays
# ---------------------------------------------------------------------------

ARR_CONCEPTS = {
    "arr_fundamentals": {
        "name": "Array Fundamentals",
        "short": "Fundamentals",
        "summary": "Understanding what arrays/lists store, how they are ordered, and when to use them.",
        "key_terms": ["ordered collection", "element", "index", "mutable"],
        "explanation": (
            "An array or Python list stores elements in a defined order, so each element has a position. "
            "Lists can hold values like numbers or strings and let you access, update, and iterate over them. "
            "Choosing an array is useful when order matters and you need fast access by position."
        ),
        "example_code": "nums = [10, 20, 30, 40]\nprint(nums[0])   # 10\nnums[2] = 35\nprint(nums)      # [10, 20, 35, 40]",
        "example_text": "The list [10, 20, 30, 40] keeps items in order; nums[0] is 10 and updating index 2 changes the third element.",
        "practice": "Create a list of five integers, print the first and last elements, then change one value.",
        "checklist": [
            "Do I know what an element and index are?",
            "Can I explain why order matters in an array?",
            "Can I read and update a value in a Python list?",
        ],
    },
    "arr_indexing": {
        "name": "Indexing and Traversal",
        "short": "Indexing",
        "summary": "Accessing elements by position and visiting elements in sequence.",
        "key_terms": ["zero-based index", "negative index", "iteration", "bounds"],
        "explanation": (
            "Array indexing starts at 0 in Python, so the first element is at index 0 and the last is at len(arr) - 1. "
            "Negative indexes count from the end, where -1 is the last element. Traversal means visiting elements one by one, "
            "often with a for loop, while staying within valid index bounds."
        ),
        "example_code": "arr = ['a', 'b', 'c']\nfor i in range(len(arr)):\n    print(i, arr[i])",
        "example_text": "For ['a', 'b', 'c'], valid indexes are 0, 1, 2; arr[-1] gives 'c' and the loop visits each element in order.",
        "practice": "Write a loop that prints each index and value in a list, then access the last item using a negative index.",
        "checklist": [
            "Can I identify the valid index range for a list?",
            "Do I understand zero-based and negative indexing?",
            "Can I traverse an array without going out of bounds?",
        ],
    },
    "arr_insert_delete": {
        "name": "Insertion and Deletion",
        "short": "Insert/Delete",
        "summary": "Adding or removing elements and understanding how other elements shift.",
        "key_terms": ["append", "insert", "pop", "shift"],
        "explanation": (
            "Inserting or deleting in an array can change the positions of other elements. "
            "In Python, append() adds to the end, insert(i, x) places x at index i, and pop(i) removes and returns the element at i. "
            "Operations in the middle require shifting elements, which costs more time than changing the end."
        ),
        "example_code": "arr = [1, 2, 4]\narr.insert(2, 3)  # [1, 2, 3, 4]\narr.pop(1)        # removes 2 -> [1, 3, 4]",
        "example_text": "Inserting 3 at index 2 shifts 4 to the right; popping index 1 removes 2 and shifts later elements left.",
        "practice": "Start with [5, 6, 8], insert 7 at the correct position, then remove 6 and print the final list.",
        "checklist": [
            "Do I know the difference between append, insert, and pop?",
            "Can I predict how elements shift after insertion or deletion?",
            "Can I choose the right operation for the end vs middle of a list?",
        ],
    },
    "arr_searching": {
        "name": "Searching",
        "short": "Searching",
        "summary": "Finding whether a value exists in an array and where it is located.",
        "key_terms": ["linear search", "target", "found/not found", "comparison"],
        "explanation": (
            "Searching checks array elements for a target value. Linear search examines elements one by one until it finds the target "
            "or reaches the end. It works on unsorted arrays and returns a position or indicates that the value is not present."
        ),
        "example_code": "def linear_search(arr, target):\n    for i, v in enumerate(arr):\n        if v == target:\n            return i\n    return -1",
        "example_text": "Searching for 7 in [3, 7, 2] checks 3, then 7, and returns index 1; searching for 9 returns -1.",
        "practice": "Write a linear search that returns the index of a target in a list, or -1 if it is missing.",
        "checklist": [
            "Can I describe how linear search moves through an array?",
            "Do I know what to return when the target is not found?",
            "Can I trace the comparisons for a small example?",
        ],
    },
    "arr_complexity": {
        "name": "Time Complexity Basics",
        "short": "Complexity",
        "summary": "Estimating how array operation cost grows as input size increases.",
        "key_terms": ["Big-O", "O(1)", "O(n)", "input size"],
        "explanation": (
            "Time complexity describes how the number of steps grows with input size n. "
            "Accessing an array element by index is usually O(1) because it takes constant time. "
            "Scanning, inserting in the middle, or deleting from the middle often takes O(n) because elements may be checked or shifted."
        ),
        "example_code": "arr = [5, 6, 7, 8]\nx = arr[2]      # O(1)\nfor v in arr:    # O(n)\n    print(v)",
        "example_text": "Reading arr[2] does not depend on list size, but looping through all elements takes time proportional to n.",
        "practice": "Classify index access, full traversal, and middle insertion as O(1) or O(n) and explain why.",
        "checklist": [
            "Do I know what O(1) and O(n) mean?",
            "Can I identify which array operations require scanning or shifting?",
            "Can I compare operations by how they scale with n?",
        ],
    },
}

ARR_DIAGNOSTIC = [
    _question("arr_d1", "arr_fundamentals", "What best describes a Python list used as an array?",
              [("A", "An ordered collection where each element has an index"),
               ("B", "A collection that stores only unique unordered values"),
               ("C", "A mapping from keys to values only"),
               ("D", "A fixed file stored on disk")],
              "A", "A list stores elements in order, and each element can be accessed by its index.", 1),
    _question("arr_d2", "arr_indexing", "Given arr = [10, 20, 30, 40], what is arr[1]?",
              [("A", "10"), ("B", "20"), ("C", "30"), ("D", "40")],
              "B", "Python uses zero-based indexing, so index 1 refers to the second element, 20.", 1),
    _question("arr_d3", "arr_insert_delete", "After arr = [1, 2, 4] and arr.insert(2, 3), what is arr?",
              [("A", "[1, 3, 2, 4]"), ("B", "[1, 2, 3, 4]"),
               ("C", "[1, 2, 4, 3]"), ("D", "[3, 1, 2, 4]")],
              "B", "insert(2, 3) places 3 at index 2, shifting 4 to the right to produce [1, 2, 3, 4].", 2),
    _question("arr_d4", "arr_searching", "In linear search, when does the algorithm stop?",
              [("A", "After checking only the first element"),
               ("B", "Only after sorting the array"),
               ("C", "When it finds the target or reaches the end"),
               ("D", "When it has checked half the array")],
              "C", "Linear search checks elements sequentially and stops early if the target is found; otherwise it continues to the end.", 2),
    _question("arr_d5", "arr_complexity", "What is the time complexity of accessing arr[i] by index?",
              [("A", "O(1)"), ("B", "O(log n)"), ("C", "O(n)"), ("D", "O(n^2)")],
              "A", "Index access reads a position directly and takes constant time, independent of array size.", 2),
    _question("arr_d6", "arr_indexing", "For arr = ['p', 'q', 'r', 's'], which expression returns the last element?",
              [("A", "arr[4]"), ("B", "arr[-1]"), ("C", "arr[0]"), ("D", "arr[-5]")],
              "B", "Negative indexing counts from the end in Python, so arr[-1] returns 's'.", 2),
    _question("arr_d7", "arr_insert_delete", "Why is deleting an element from the middle of an array usually costly?",
              [("A", "It makes all values become zero"),
               ("B", "It requires changing the array name"),
               ("C", "Elements after it must be shifted"),
               ("D", "Python forbids middle deletion")],
              "C", "After removing a middle element, later elements move left to fill the gap, which can take O(n) time.", 3),
    _question("arr_d8", "arr_complexity", "Which operation is most likely O(n) for a list of size n?",
              [("A", "Reading arr[0]"), ("B", "Updating arr[3] = 9"),
               ("C", "Finding a value with linear search"), ("D", "Getting len(arr) in Python")],
              "C", "Linear search may compare against every element, so its time grows linearly with n.", 3),
]

ARR_PRACTICE = [
    _question("arr_p1", "arr_fundamentals", "Which code creates a list of three integers in Python?",
              [("A", "nums = (1, 2, 3)"), ("B", "nums = [1, 2, 3]"),
               ("C", "nums = {1: 2: 3}"), ("D", "nums = '1, 2, 3'")],
              "B", "Square brackets create a Python list; (1, 2, 3) is a tuple, not a list.", 1),
    _question("arr_p2", "arr_indexing", "What does this loop print?\narr = [4, 5, 6]\nfor x in arr:\n    print(x)",
              [("A", "0 1 2"), ("B", "4 5 6"), ("C", "6 5 4"), ("D", "1 2 3")],
              "B", "Iterating directly over a list visits each element in order, printing 4, 5, and 6.", 1),
    _question("arr_p3", "arr_insert_delete", "What is the result of this code?\narr = [10, 20, 30]\narr.append(40)",
              [("A", "[40, 10, 20, 30]"), ("B", "[10, 20, 40, 30]"),
               ("C", "[10, 20, 30, 40]"), ("D", "[10, 20, 30]")],
              "C", "append() adds a new element to the end of the list, producing [10, 20, 30, 40].", 1),
    _question("arr_p4", "arr_searching", "Using linear search on arr = [5, 8, 2, 9], what index is returned for target 2?",
              [("A", "0"), ("B", "1"), ("C", "2"), ("D", "-1")],
              "C", "Linear search checks 5 (index 0), 8 (index 1), then 2 (index 2) and returns index 2.", 2),
    _question("arr_p5", "arr_complexity", "Which statement about array traversal is correct?",
              [("A", "It is O(1) because arrays are ordered"),
               ("B", "It is O(n) because each element may be visited"),
               ("C", "It is O(n^2) for any single loop"),
               ("D", "It has no relation to input size")],
              "B", "Visiting every element once means work grows linearly with the number of elements, so traversal is O(n).", 2),
    _question("arr_p6", "arr_fundamentals", "After this code, what is nums?\nnums = [3, 6, 9]\nnums[1] = 7",
              [("A", "[3, 6, 9]"), ("B", "[7, 6, 9]"), ("C", "[3, 7, 9]"), ("D", "[3, 6, 7]")],
              "C", "Index 1 is the second element. Assigning 7 replaces 6, giving [3, 7, 9].", 2),
    _question("arr_p7", "arr_searching", "What should a linear search function return if the target is not in the array?",
              [("A", "The first element"),
               ("B", "A value indicating not found, such as -1"),
               ("C", "The array length as a match"),
               ("D", "It should always raise an error")],
              "B", "A common convention is to return -1 (or another sentinel) when no element matches the target.", 3),
    _question("arr_p8", "arr_complexity", "Inserting into the middle of a Python list is usually O(n) because:",
              [("A", "Python must sort the whole list first"),
               ("B", "Index access becomes impossible"),
               ("C", "Elements after the insertion point shift right"),
               ("D", "The list is converted to a string")],
              "C", "Middle insertion requires moving later elements to make room, so the cost grows with the number of shifted elements.", 3),
]


# ---------------------------------------------------------------------------
# Topic 3: Linked Lists
# ---------------------------------------------------------------------------

LL_CONCEPTS = {
    "list_nodes": {
        "name": "Nodes and Pointers",
        "short": "Nodes and Pointers",
        "summary": "Understanding that a linked list node stores data and a pointer/reference to the next node.",
        "key_terms": ["node", "data", "next pointer", "None/null"],
        "explanation": (
            "A linked list is built from nodes. Each node stores a value and a pointer "
            "(often called next) to another node. If there is no next node, the pointer "
            "is set to None/null. Unlike arrays, nodes do not need to be next to each other in memory."
        ),
        "example_code": "class Node:\n    def __init__(self, data):\n        self.data = data\n        self.next = None\n\nn1 = Node(10)\nn2 = Node(20)\nn1.next = n2  # n1 points to n2",
        "example_text": "A node with data 10 points to a node with data 20; the second node's next is None.",
        "practice": "Draw two nodes and label each node's data and next pointer.",
        "checklist": [
            "Can I identify the data stored in a node?",
            "Can I identify where next points?",
            "Do I know what None/null means in next?",
        ],
    },
    "list_singly": {
        "name": "Singly Linked Lists",
        "short": "Singly Linked Lists",
        "summary": "Understanding a singly linked list as a chain of nodes connected by next pointers from head to tail.",
        "key_terms": ["head", "tail", "singly linked", "one direction"],
        "explanation": (
            "In a singly linked list, each node points only to the next node. The head is "
            "the first node, and the tail is the last node whose next pointer is None/null. "
            "You can move forward through the list, but not backward, because nodes have no previous pointer."
        ),
        "example_code": "head = Node(10)\nhead.next = Node(20)\nhead.next.next = Node(30)\n# head -> 10 -> 20 -> 30 -> None",
        "example_text": "The list starts at head (10), moves to 20, then 30; 30 is the tail because its next is None.",
        "practice": "Given a three-node list, identify the head, tail, and the value of tail.next.",
        "checklist": [
            "Can I identify the head node?",
            "Can I identify the tail node?",
            "Do I know why traversal goes only forward?",
        ],
    },
    "list_traversal": {
        "name": "Traversal",
        "short": "Traversal",
        "summary": "Visiting nodes one by one by following next pointers until reaching None/null.",
        "key_terms": ["current pointer", "visit", "loop", "None/null"],
        "explanation": (
            "Traversal starts at the head and uses a current pointer. At each step, you process "
            "the current node, then move current to current.next. The loop stops when current "
            "becomes None/null. If you lose the head or move pointers incorrectly, you can miss nodes."
        ),
        "example_code": "current = head\nwhile current is not None:\n    print(current.data)\n    current = current.next",
        "example_text": "Starting at head, the loop prints each node's data and stops after reaching the tail's None next pointer.",
        "practice": "Trace a list with values 5, 8, 2 and write the order of visited nodes.",
        "checklist": [
            "Did I start at head?",
            "Did I update current to current.next?",
            "Did I stop when current is None/null?",
        ],
    },
    "list_insertion": {
        "name": "Insertion",
        "short": "Insertion",
        "summary": "Adding a node by updating pointers in the correct order so the list remains connected.",
        "key_terms": ["new node", "pointer update", "head insertion", "middle insertion"],
        "explanation": (
            "To insert a node, you create it and adjust next pointers carefully. When inserting "
            "at the head, the new node points to the old head and then becomes the new head. "
            "When inserting after a node, set new_node.next first, then update the previous node's next. "
            "The order matters to avoid losing the rest of the list."
        ),
        "example_code": "new_node = Node(15)\nnew_node.next = head.next  # point to 20\nhead.next = new_node       # 10 now points to 15",
        "example_text": "Inserting 15 after 10 in 10 -> 20 gives 10 -> 15 -> 20, if pointer updates are done in order.",
        "practice": "Insert a node at the head of a two-node list and write the new head.",
        "checklist": [
            "Did I create or identify the new node?",
            "Did I set new_node.next before overwriting a needed pointer?",
            "Did I update head when inserting at the beginning?",
        ],
    },
    "list_deletion": {
        "name": "Deletion",
        "short": "Deletion",
        "summary": "Removing a node by bypassing it with pointer updates while keeping the list connected.",
        "key_terms": ["bypass", "previous node", "head deletion", "reconnect"],
        "explanation": (
            "To delete a node, you change pointers so no node in the list points to it. "
            "If deleting the head, move head to head.next. If deleting a middle node, set "
            "previous.next to current.next. You must keep a reference to the previous node, "
            "because singly linked nodes cannot move backward."
        ),
        "example_code": "# delete node with value 20 from 10 -> 20 -> 30\nprevious = head        # node 10\ncurrent = head.next    # node 20\nprevious.next = current.next  # 10 -> 30",
        "example_text": "By making 10 point to 30, node 20 is removed from the list chain.",
        "practice": "Delete the head from a three-node list and identify the new head.",
        "checklist": [
            "Do I know which node comes before the deleted node?",
            "Did I update head if the first node was removed?",
            "Does the remaining list still connect correctly?",
        ],
    },
}

LL_DIAGNOSTIC = [
    _question("ll_d1", "list_nodes", "What does a node in a singly linked list usually contain?",
              [("A", "Data and a next pointer"), ("B", "Only data"),
               ("C", "Data and two indexes"), ("D", "Only a pointer")],
              "A", "A singly linked list node stores its data and a pointer/reference to the next node.", 1),
    _question("ll_d2", "list_singly", "In a singly linked list, what is the head?",
              [("A", "The first node in the list"), ("B", "The last node in the list"),
               ("C", "A node with no data"), ("D", "The middle node")],
              "A", "The head is the first node in the list and the usual starting point for traversal.", 1),
    _question("ll_d3", "list_traversal", "When traversing a singly linked list, when should the loop stop?",
              [("A", "When current is None/null"), ("B", "After one node"),
               ("C", "When data is zero"), ("D", "When head changes")],
              "A", "Traversal continues by following next pointers and stops when the current pointer becomes None/null.", 2),
    _question("ll_d4", "list_insertion", "When inserting a new node after a given node, which step should happen first?",
              [("A", "Set new_node.next to the next node"), ("B", "Delete the next node"),
               ("C", "Set head to None"), ("D", "Traverse to the tail")],
              "A", "You should set new_node.next first so you do not lose the reference to the rest of the list.", 2),
    _question("ll_d5", "list_deletion", "How do you delete a middle node in a singly linked list?",
              [("A", "Make previous.next point to current.next"), ("B", "Set current.next to previous"),
               ("C", "Only remove its data"), ("D", "Move head to tail")],
              "A", "Deleting a middle node means bypassing it by linking the previous node directly to the node after it.", 2),
    _question("ll_d6", "list_nodes", "If a node's next pointer is None/null, what does that indicate?",
              [("A", "It is the last node in the list"), ("B", "It is the head node"),
               ("C", "The list is circular"), ("D", "The node has no data")],
              "A", "A next pointer of None/null means there is no node after it, so it is the tail/last node.", 3),
    _question("ll_d7", "list_traversal", "A list is head -> 4 -> 7 -> 9 -> None. What does current point to after two updates of current = current.next?",
              [("A", "The node with value 9"), ("B", "The node with value 4"),
               ("C", "The node with value 7"), ("D", "None")],
              "A", "Starting at 4, one update moves to 7 and a second update moves to 9.", 3),
    _question("ll_d8", "list_deletion", "What is the correct way to delete the head node of a non-empty singly linked list?",
              [("A", "Set head to head.next"), ("B", "Set head.next to head"),
               ("C", "Set tail to head"), ("D", "Set head.data to None only")],
              "A", "Removing the head means the second node becomes the new head, so head is updated to head.next.", 3),
]

LL_PRACTICE = [
    _question("ll_p1", "list_nodes", "Which statement about a singly linked list node is correct?",
              [("A", "Its next pointer can refer to another node"), ("B", "It must store two next pointers"),
               ("C", "It cannot store data"), ("D", "It always points to head")],
              "A", "In a singly linked list, each node stores data and a next pointer that may refer to another node or None/null.", 1),
    _question("ll_p2", "list_singly", "What makes a linked list singly linked?",
              [("A", "Each node points only to the next node"), ("B", "It has only one node"),
               ("C", "It stores only one data type"), ("D", "It can be traversed both ways")],
              "A", "A singly linked list has one forward pointer per node, so traversal moves in one direction.", 1),
    _question("ll_p3", "list_traversal", "What is the first step in traversing a singly linked list?",
              [("A", "Set current to head"), ("B", "Set head to None"),
               ("C", "Set current to tail"), ("D", "Delete the first node")],
              "A", "Traversal begins at the head, so current should start at head before following next pointers.", 2),
    _question("ll_p4", "list_insertion", "To insert a new node at the head of a singly linked list, what should you do?",
              [("A", "Point new_node.next to old head, then update head"),
               ("B", "Point old head.next to new_node only"),
               ("C", "Set new_node.next to None always"), ("D", "Replace the tail with new_node")],
              "A", "For head insertion, the new node must link to the old head, and then head must be updated to the new node.", 2),
    _question("ll_p5", "list_deletion", "Why do you need the previous node when deleting a middle node in a singly linked list?",
              [("A", "To reconnect previous.next to current.next"), ("B", "To move backward from current"),
               ("C", "To create a new head"), ("D", "To change the node's data type")],
              "A", "Singly linked nodes have no backward pointer, so the previous node is needed to bypass the deleted node.", 2),
    _question("ll_p6", "list_nodes", "In the chain A -> B -> None, what is the value of B.next?",
              [("A", "None/null"), ("B", "A"), ("C", "B"), ("D", "head")],
              "A", "B is the last node in this chain, so its next pointer is None/null.", 3),
    _question("ll_p7", "list_traversal", "A list contains 1 -> 2 -> 3 -> None. Which sequence shows correct traversal visits?",
              [("A", "1, 2, 3"), ("B", "3, 2, 1"), ("C", "1, 3, 2"), ("D", "2, 1, 3")],
              "A", "Singly linked list traversal follows next pointers from head to tail, visiting nodes in order.", 3),
    _question("ll_p8", "list_insertion", "You insert node X after node P in P -> Q. Which final structure is correct?",
              [("A", "P -> X -> Q"), ("B", "X -> P -> Q"),
               ("C", "P -> Q -> X -> P"), ("D", "P -> Q and X -> Q")],
              "A", "After inserting X after P, P should point to X and X should point to Q, preserving the rest of the list.", 3),
]


# ---------------------------------------------------------------------------
# Topic 4: Stacks
# ---------------------------------------------------------------------------

STACK_CONCEPTS = {
    "stack_lifo": {
        "name": "LIFO Principle",
        "short": "LIFO",
        "summary": "Understanding that the last item pushed onto a stack is the first one removed.",
        "key_terms": ["LIFO", "top", "order", "stack"],
        "explanation": (
            "A stack follows the Last-In, First-Out (LIFO) principle. New elements are added "
            "at the top, and removals also happen at the top. This means the most recently "
            "added item is always the next item to be removed."
        ),
        "example_code": "stack = []\nstack.append('A')\nstack.append('B')\nstack.append('C')\nprint(stack.pop())  # C",
        "example_text": "If you push A, then B, then C, popping returns C first because it was last in.",
        "practice": "Write down the pop order after pushing 1, 2, 3 onto an empty stack.",
        "checklist": [
            "Can I explain what LIFO means?",
            "Do I know which end changes in a stack?",
            "Can I predict removal order from insertion order?",
        ],
    },
    "stack_push": {
        "name": "Push Operation",
        "short": "Push",
        "summary": "Adding a new element to the top of the stack.",
        "key_terms": ["push", "top", "insert", "grow"],
        "explanation": (
            "Push adds an element to the top of the stack. After a push, the new element becomes "
            "the top item and the stack size increases by one. Only the top is affected; elements "
            "below remain in their previous order."
        ),
        "example_code": "stack = [10, 20]\nstack.append(30)  # push 30\n# stack is now [10, 20, 30], top is 30",
        "example_text": "Pushing 30 onto [10, 20] places 30 at the top, making the stack [10, 20, 30].",
        "practice": "Start with an empty stack and perform three pushes, drawing the stack after each one.",
        "checklist": [
            "Where does the new element go?",
            "What becomes the new top?",
            "How does stack size change after push?",
        ],
    },
    "stack_pop": {
        "name": "Pop Operation",
        "short": "Pop",
        "summary": "Removing and returning the top element from the stack.",
        "key_terms": ["pop", "remove", "return", "top"],
        "explanation": (
            "Pop removes the top element from the stack and returns it. After a pop, the element "
            "below it becomes the new top and the stack size decreases by one. Popping from an "
            "empty stack is an error because there is nothing to remove."
        ),
        "example_code": "stack = [10, 20, 30]\nvalue = stack.pop()  # removes 30\n# value is 30, stack is now [10, 20]",
        "example_text": "Popping [10, 20, 30] returns 30 and leaves [10, 20] with 20 on top.",
        "practice": "Pop elements from a stack until it is empty, writing the returned value each time.",
        "checklist": [
            "Which element does pop remove?",
            "Does pop return a value?",
            "What happens if the stack is empty?",
        ],
    },
    "stack_peek": {
        "name": "Peek Operation",
        "short": "Peek",
        "summary": "Viewing the top element without removing it from the stack.",
        "key_terms": ["peek", "top", "inspect", "non-destructive"],
        "explanation": (
            "Peek returns the value at the top of the stack without removing it. The stack's "
            "contents and size stay the same after a peek. This is useful when you need to "
            "inspect the next item before deciding whether to pop it."
        ),
        "example_code": "stack = [10, 20, 30]\ntop = stack[-1]  # peek\n# top is 30, stack is still [10, 20, 30]",
        "example_text": "Peeking at [10, 20, 30] gives 30, but the stack remains unchanged.",
        "practice": "Perform peek on a stack, then pop, and compare what changed in the stack each time.",
        "checklist": [
            "Does peek remove the top element?",
            "Does stack size change after peek?",
            "How is peek different from pop?",
        ],
    },
    "stack_applications": {
        "name": "Stack Applications",
        "short": "Applications",
        "summary": "Recognising common problems where stacks are the right data structure.",
        "key_terms": ["undo", "backtracking", "brackets", "function calls"],
        "explanation": (
            "Stacks are useful when the most recent action must be handled first. Common "
            "applications include undo/redo history, backtracking, checking balanced brackets, "
            "and managing function calls. Choosing a stack fits problems with LIFO behavior."
        ),
        "example_code": "history = []\nhistory.append('type A')  # action\nhistory.append('type B')  # action\nhistory.pop()             # undo: removes 'type B'",
        "example_text": "An undo feature uses a stack because the most recent action is undone first.",
        "practice": "List two real problems where the last action should be reversed first.",
        "checklist": [
            "Does the problem need LIFO behavior?",
            "Is the most recent item processed first?",
            "Can I name a real stack application?",
        ],
    },
}

STACK_DIAGNOSTIC = [
    _question("st_d1", "stack_lifo", "Which statement best describes a stack?",
              [("A", "Last in, first out"), ("B", "First in, first out"),
               ("C", "Items removed randomly"), ("D", "Largest item removed first")],
              "A", "A stack follows LIFO: the last element pushed is the first one removed.", 1),
    _question("st_d2", "stack_push", "What does the push operation do?",
              [("A", "Removes the top element"), ("B", "Adds an element to the top"),
               ("C", "Reads the bottom element"), ("D", "Sorts the stack")],
              "B", "Push adds a new element at the top of the stack.", 1),
    _question("st_d3", "stack_pop", "After pushing 5, 8, 3 onto an empty stack, what does pop return?",
              [("A", "5"), ("B", "8"), ("C", "3"), ("D", "An empty stack")],
              "C", "3 was pushed last, so pop removes and returns 3 first.", 2),
    _question("st_d4", "stack_peek", "What does peek return for stack [4, 7, 9] (top is 9)?",
              [("A", "4, and removes it"), ("B", "9, and removes it"),
               ("C", "9, without removing it"), ("D", "7, without removing it")],
              "C", "Peek inspects the top element, 9, but leaves the stack unchanged.", 2),
    _question("st_d5", "stack_applications", "Which problem is a natural fit for a stack?",
              [("A", "Serving customers in arrival order"), ("B", "Undoing the most recent edit"),
               ("C", "Finding the smallest value in a list"), ("D", "Storing records by ID")],
              "B", "Undo reverses the most recent action first, which matches LIFO behavior.", 1),
    _question("st_d6", "stack_lifo", "Start empty. Push A, push B, pop, push C. What is the top?",
              [("A", "A"), ("B", "B"), ("C", "C"), ("D", "Empty")],
              "C", "After A,B the top is B; pop removes B, leaving A; push C makes C the top.", 2),
    _question("st_d7", "stack_pop", "How is pop different from peek?",
              [("A", "Pop removes the top; peek does not"), ("B", "Peek removes the top; pop does not"),
               ("C", "Both remove the bottom element"), ("D", "Both leave the stack unchanged")],
              "A", "Pop removes and returns the top element, while peek only returns it.", 3),
    _question("st_d8", "stack_applications", "A browser back button returns to the most recent page. Why use a stack?",
              [("A", "Pages need alphabetical order"), ("B", "The oldest page is visited first"),
               ("C", "The most recent page is visited first"), ("D", "Pages are accessed randomly")],
              "C", "Back navigation is LIFO: the last visited page is the first one returned to.", 3),
]

STACK_PRACTICE = [
    _question("st_p1", "stack_lifo", "If items are pushed in order 1, 2, 3, which is popped first?",
              [("A", "1"), ("B", "2"), ("C", "3"), ("D", "All at once")],
              "C", "With LIFO, the last item pushed (3) is the first item popped.", 1),
    _question("st_p2", "stack_push", "Stack is [2, 4] with top 4. After push(6), what is the stack?",
              [("A", "[6, 2, 4]"), ("B", "[2, 4, 6]"), ("C", "[2, 6, 4]"), ("D", "[2, 4]")],
              "B", "Push places the new element at the top, so 6 goes after 4.", 1),
    _question("st_p3", "stack_pop", "What happens when you pop from an empty stack?",
              [("A", "Returns 0"), ("B", "Returns the bottom"),
               ("C", "It is an error/underflow"), ("D", "A new element is created")],
              "C", "Popping an empty stack causes an underflow error because no element exists.", 1),
    _question("st_p4", "stack_peek", "After peeking at the top of stack [1, 5, 8], what is the stack?",
              [("A", "[1, 5]"), ("B", "[1, 5, 8]"), ("C", "[5, 8]"), ("D", "[8]")],
              "B", "Peek does not remove elements, so the stack remains [1, 5, 8].", 2),
    _question("st_p5", "stack_applications", "Why are stacks useful for checking balanced brackets?",
              [("A", "Brackets are sorted by value"), ("B", "The most recent open bracket must close first"),
               ("C", "All brackets close at the end"), ("D", "Brackets are processed randomly")],
              "B", "Balanced brackets require the latest opening bracket to be matched first, a LIFO pattern.", 2),
    _question("st_p6", "stack_push", "Start empty. Push 10, push 20, push 30. Which element is at the top?",
              [("A", "10"), ("B", "20"), ("C", "30"), ("D", "Empty")],
              "C", "Each push adds to the top, so 30, pushed last, is at the top.", 2),
    _question("st_p7", "stack_peek", "Stack is [7, 4]. You peek, then pop. What value is returned by pop?",
              [("A", "7"), ("B", "4"), ("C", "Both 7 and 4"), ("D", "No value")],
              "B", "Peek returns 4 without removing it; the following pop removes and returns 4.", 3),
    _question("st_p8", "stack_lifo", "Start empty. Push X, push Y, push Z, pop, pop. What remains on top?",
              [("A", "X"), ("B", "Y"), ("C", "Z"), ("D", "Empty")],
              "A", "Push gives [X,Y,Z]; first pop removes Z, second removes Y, leaving X on top.", 3),
]


# ---------------------------------------------------------------------------
# Topic 5: Queues
# ---------------------------------------------------------------------------

QUEUE_CONCEPTS = {
    "queue_fifo": {
        "name": "FIFO Principle",
        "short": "FIFO",
        "summary": "A queue processes elements in first-in, first-out order.",
        "key_terms": ["FIFO", "order", "first in", "first out"],
        "explanation": (
            "A queue follows the First-In, First-Out (FIFO) principle: the element added "
            "earliest is removed earliest. New elements join at the rear, and removals happen "
            "from the front, preserving arrival order."
        ),
        "example_code": "queue = []\nqueue.append('A')  # enqueue\nqueue.append('B')\nprint(queue.pop(0))  # dequeues 'A'",
        "example_text": "If customers arrive in order A, B, C, they are served in order A, B, C.",
        "practice": "Write three values enqueued in order and predict the order they are dequeued.",
        "checklist": [
            "Which element was inserted first?",
            "Which element should be removed first?",
            "Does removal order match arrival order?",
        ],
    },
    "queue_enqueue": {
        "name": "Enqueue",
        "short": "Enqueue",
        "summary": "Enqueue adds a new element to the rear of the queue.",
        "key_terms": ["enqueue", "insert", "rear", "add"],
        "explanation": (
            "Enqueue is the operation that inserts an element into a queue. The new element is "
            "placed at the rear (back) of the queue. Elements already in the queue keep their "
            "relative order, and the front element does not change unless the queue was empty."
        ),
        "example_code": "queue = [10, 20]\nqueue.append(30)  # enqueue 30 at rear\n# queue is now [10, 20, 30]",
        "example_text": "Enqueuing 30 into [10, 20] makes 30 the new rear; 10 remains at the front.",
        "practice": "Start with an empty queue, enqueue 5 then 8, and identify the front and rear.",
        "checklist": [
            "Is the new element added at the rear?",
            "Did the front element stay the same?",
            "Did the queue size increase by one?",
        ],
    },
    "queue_dequeue": {
        "name": "Dequeue",
        "short": "Dequeue",
        "summary": "Dequeue removes and returns the front element of the queue.",
        "key_terms": ["dequeue", "remove", "front", "return"],
        "explanation": (
            "Dequeue is the operation that removes the element at the front of the queue. Because "
            "queues are FIFO, the removed element is the one that has been in the queue the longest. "
            "After dequeue, the next element becomes the new front, unless the queue becomes empty."
        ),
        "example_code": "queue = [10, 20, 30]\nitem = queue.pop(0)  # dequeue from front\n# item == 10, queue is [20, 30]",
        "example_text": "Dequeuing from [10, 20, 30] removes 10; 20 becomes the new front.",
        "practice": "Dequeue from [4, 7, 9] twice and write the returned values and final queue.",
        "checklist": [
            "Was the front element removed?",
            "Which element became the new front?",
            "Did the queue size decrease by one?",
        ],
    },
    "queue_front_rear": {
        "name": "Front and Rear",
        "short": "Front/Rear",
        "summary": "Front and rear mark where elements leave and enter a queue.",
        "key_terms": ["front", "rear", "head", "tail"],
        "explanation": (
            "A queue has two ends: the front and the rear. The front is where dequeue removes an "
            "element, and the rear is where enqueue adds an element. Tracking both ends correctly "
            "is essential for maintaining FIFO order and avoiding off-by-one errors."
        ),
        "example_code": "queue = [10, 20, 30]\nfront = queue[0]   # 10\nrear = queue[-1]   # 30",
        "example_text": "In [10, 20, 30], 10 is at the front and 30 is at the rear.",
        "practice": "Given a queue after several operations, label the current front and rear values.",
        "checklist": [
            "Where does enqueue happen?",
            "Where does dequeue happen?",
            "Can front and rear refer to the same element?",
        ],
    },
    "queue_applications": {
        "name": "Queue Applications",
        "short": "Applications",
        "summary": "Queues are used when tasks or data must be handled in arrival order.",
        "key_terms": ["scheduling", "buffer", "BFS", "task queue"],
        "explanation": (
            "Queues appear wherever fairness or arrival order matters. Common examples include "
            "printer job queues, operating system task scheduling, message buffers, and "
            "breadth-first search (BFS), which explores graph nodes in the order they are discovered."
        ),
        "example_code": "from collections import deque\npending = deque(['job1', 'job2'])\npending.append('job3')\nnext_job = pending.popleft()",
        "example_text": "A printer queue processes job1 before job2 because job1 arrived first.",
        "practice": "Name a real-world queue and identify what is enqueued, dequeued, front, and rear.",
        "checklist": [
            "Does the problem require first-come, first-served handling?",
            "What represents an element in the queue?",
            "Why would a stack be wrong for this case?",
        ],
    },
}

QUEUE_DIAGNOSTIC = [
    _question("qu_d1", "queue_fifo", "What does FIFO mean in a queue?",
              [("A", "First In, First Out"), ("B", "First In, Final Out"),
               ("C", "Fast In, Fast Out"), ("D", "First Item, Frequent Output")],
              "A", "FIFO means the first element added to the queue is the first one removed.", 1),
    _question("qu_d2", "queue_enqueue", "Where is a new element placed during an enqueue operation?",
              [("A", "At the front of the queue"), ("B", "At the rear of the queue"),
               ("C", "In the middle of the queue"), ("D", "It replaces the front element")],
              "B", "Enqueue inserts a new element at the rear, preserving the order of existing elements.", 1),
    _question("qu_d3", "queue_dequeue", "What does dequeue remove from a non-empty queue?",
              [("A", "The rear element"), ("B", "A random element"),
               ("C", "The front element"), ("D", "All elements at once")],
              "C", "Dequeue removes the front element, which is the oldest element in a FIFO queue.", 1),
    _question("qu_d4", "queue_front_rear", "In queue [5, 8, 12], which values are front and rear?",
              [("A", "Front is 12, rear is 5"), ("B", "Front is 5, rear is 12"),
               ("C", "Front is 8, rear is 12"), ("D", "Front is 5, rear is 8")],
              "B", "The front is the first element (5), and the rear is the last element (12).", 2),
    _question("qu_d5", "queue_fifo", "Enqueue 1, 2, 3 in order, then dequeue once. What is returned?",
              [("A", "1"), ("B", "2"), ("C", "3"), ("D", "Nothing is returned")],
              "A", "Queues remove the earliest inserted element first, so 1 is dequeued.", 2),
    _question("qu_d6", "queue_applications", "Which scenario best fits a queue?",
              [("A", "Undoing the most recent editor action"), ("B", "Serving print jobs in arrival order"),
               ("C", "Accessing array elements by index"), ("D", "Sorting numbers in place")],
              "B", "Print jobs should be handled first-come, first-served, which matches FIFO behavior.", 2),
    _question("qu_d7", "queue_dequeue", "After dequeuing once from [4, 7, 9], what is the new front?",
              [("A", "4"), ("B", "7"), ("C", "9"), ("D", "The queue has no front")],
              "B", "Dequeue removes 4 from the front, so 7 becomes the new front element.", 3),
    _question("qu_d8", "queue_front_rear", "A queue has one element, 42. Which statement is correct?",
              [("A", "Front is 42, rear is empty"), ("B", "Rear is 42, front is empty"),
               ("C", "Front and rear both refer to 42"), ("D", "A one-element queue has no rear")],
              "C", "When a queue contains one element, that same element is both the front and the rear.", 3),
]

QUEUE_PRACTICE = [
    _question("qu_p1", "queue_fifo", "Which order will elements leave a queue?",
              [("A", "Last in, first out"), ("B", "First in, first out"),
               ("C", "Random order"), ("D", "Alphabetical order")],
              "B", "A queue removes elements in FIFO order: the earliest inserted leaves first.", 1),
    _question("qu_p2", "queue_enqueue", "Starting with an empty queue, you enqueue 5 then 8. Which is at the rear?",
              [("A", "5"), ("B", "8"), ("C", "Both 5 and 8"), ("D", "Neither, the queue is empty")],
              "B", "Each enqueue adds at the rear, so after enqueuing 5 then 8, 8 is at the rear.", 1),
    _question("qu_p3", "queue_dequeue", "Dequeuing from [A, B, C] returns which value?",
              [("A", "A"), ("B", "B"), ("C", "C"), ("D", "B and C")],
              "A", "Dequeue removes the front element; in [A, B, C], A is at the front.", 1),
    _question("qu_p4", "queue_front_rear", "Which operation happens at the front of a queue?",
              [("A", "Enqueue"), ("B", "Dequeue"), ("C", "Sorting"), ("D", "Copying the whole queue")],
              "B", "Dequeue removes elements from the front, while enqueue adds elements at the rear.", 2),
    _question("qu_p5", "queue_applications", "Why is BFS commonly implemented with a queue?",
              [("A", "It needs last-discovered nodes first"), ("B", "It explores nodes in discovery order"),
               ("C", "It sorts nodes by value"), ("D", "It avoids visiting nodes")],
              "B", "BFS visits nodes in the order they are discovered, which matches FIFO queue behavior.", 2),
    _question("qu_p6", "queue_fifo", "Enqueue 10, 20, 30, dequeue once, enqueue 40. What is the queue?",
              [("A", "[10, 20, 30, 40]"), ("B", "[20, 30, 40]"),
               ("C", "[40, 20, 30]"), ("D", "[10, 20, 40]")],
              "B", "10 is dequeued from the front, then 40 is enqueued at the rear, giving [20, 30, 40].", 3),
    _question("qu_p7", "queue_enqueue", "After enqueueing 9 into [3, 6], which statement is true?",
              [("A", "9 becomes the front element"), ("B", "3 is removed from the queue"),
               ("C", "9 becomes the rear element"), ("D", "The queue becomes [9, 3, 6]")],
              "C", "Enqueue adds the new element at the rear, so the queue becomes [3, 6, 9].", 2),
    _question("qu_p8", "queue_applications", "A call center answers callers in the order they arrive. What structure fits best?",
              [("A", "Stack, because the last caller waits least"), ("B", "Queue, because first callers are answered first"),
               ("C", "Tree, because callers have branches"), ("D", "Graph, because calls are random")],
              "B", "A call center is first-come, first-served, so a queue's FIFO behavior is appropriate.", 3),
]


# ---------------------------------------------------------------------------
# Topic 6: Searching and Sorting
# ---------------------------------------------------------------------------

SS_CONCEPTS = {
    "ss_linear": {
        "name": "Linear Search",
        "short": "Linear Search",
        "summary": "Checking elements one by one from start to end until the target is found or the list ends.",
        "key_terms": ["sequential", "target", "unsorted", "scan"],
        "explanation": (
            "Linear search examines each element in order, comparing it with the target value. "
            "It works on both sorted and unsorted lists. If the target is found, the search stops; "
            "if every element is checked without a match, the target is not in the list."
        ),
        "example_code": "def linear_search(arr, target):\n    for i, value in enumerate(arr):\n        if value == target:\n            return i\n    return -1",
        "example_text": "Searching for 7 in [4, 2, 7, 1] checks 4, 2, then finds 7 at index 2.",
        "practice": "Trace a linear search on a short unsorted list and count how many comparisons are made.",
        "checklist": [
            "Do I check elements in order?",
            "Do I stop when the target is found?",
            "Do I return not found after checking all elements?",
        ],
    },
    "ss_binary": {
        "name": "Binary Search",
        "short": "Binary Search",
        "summary": "Finding a target in a sorted list by repeatedly halving the search range.",
        "key_terms": ["sorted", "midpoint", "halve", "search range"],
        "explanation": (
            "Binary search works only on a sorted list. It compares the target with the middle element: "
            "if equal, it returns the position; if the target is smaller, it searches the left half; "
            "if larger, it searches the right half. Repeating this halves the search range each time."
        ),
        "example_code": "def binary_search(arr, target):\n    lo, hi = 0, len(arr) - 1\n    while lo <= hi:\n        mid = (lo + hi) // 2\n        if arr[mid] == target:\n            return mid\n        if arr[mid] < target:\n            lo = mid + 1\n        else:\n            hi = mid - 1\n    return -1",
        "example_text": "In [1, 3, 5, 7, 9], searching for 7 checks middle 5, then searches the right half and finds 7.",
        "practice": "Run binary search on a sorted list of 7 numbers and write the middle value at each step.",
        "checklist": [
            "Is the input list sorted before searching?",
            "Do I compare the target with the middle element?",
            "Do I discard the half that cannot contain the target?",
        ],
    },
    "ss_bubble": {
        "name": "Bubble Sort",
        "short": "Bubble Sort",
        "summary": "Sorting by repeatedly comparing adjacent elements and swapping them if they are in the wrong order.",
        "key_terms": ["adjacent", "swap", "pass", "sorted end"],
        "explanation": (
            "Bubble sort makes repeated passes through the list. In each pass, it compares adjacent pairs "
            "and swaps them when they are out of order. After each pass, the next largest unsorted value "
            "moves to its correct position at the end. The list is sorted when a pass makes no swaps."
        ),
        "example_code": "def bubble_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        for j in range(n - i - 1):\n            if arr[j] > arr[j + 1]:\n                arr[j], arr[j + 1] = arr[j + 1], arr[j]",
        "example_text": "Pass 1 on [3, 1, 2] swaps 3,1 then 3,2, giving [1, 2, 3].",
        "practice": "Perform one full bubble sort pass on [5, 2, 4, 1] and write every swap.",
        "checklist": [
            "Do I compare adjacent elements only?",
            "Do I swap when the left value is greater?",
            "Do I know how many passes may be needed?",
        ],
    },
    "ss_selection": {
        "name": "Selection Sort",
        "short": "Selection Sort",
        "summary": "Sorting by selecting the minimum unsorted element and placing it in its correct position.",
        "key_terms": ["minimum", "unsorted portion", "swap", "position"],
        "explanation": (
            "Selection sort divides the list into a sorted and unsorted portion. In each pass, it scans the "
            "unsorted portion to find the minimum element, then swaps that minimum into the next position of "
            "the sorted portion. It makes one swap per pass, placing one element correctly each time."
        ),
        "example_code": "def selection_sort(arr):\n    n = len(arr)\n    for i in range(n):\n        min_i = i\n        for j in range(i + 1, n):\n            if arr[j] < arr[min_i]:\n                min_i = j\n        arr[i], arr[min_i] = arr[min_i], arr[i]",
        "example_text": "In [4, 2, 3, 1], pass 1 selects minimum 1 and swaps it into index 0: [1, 2, 3, 4].",
        "practice": "For [7, 3, 5, 2], identify the minimum selected in each pass and the list after each swap.",
        "checklist": [
            "Do I search the whole unsorted portion for the minimum?",
            "Do I swap the minimum into the current position?",
            "Do I move the sorted boundary forward after each pass?",
        ],
    },
    "ss_complexity": {
        "name": "Basic Time Complexity Comparison",
        "short": "Complexity",
        "summary": "Comparing how the number of steps grows as input size increases for common searches and sorts.",
        "key_terms": ["time complexity", "best case", "worst case", "O(n)", "O(log n)"],
        "explanation": (
            "Time complexity describes how runtime grows with input size n. Linear search is O(n) in the worst case "
            "because it may check every element. Binary search is O(log n) on a sorted list because it halves the range. "
            "Bubble sort and selection sort are typically O(n^2) because they use nested comparisons over the list."
        ),
        "example_code": "# Growth comparison (rough steps)\n# n=16: linear 16, binary 4, bubble ~256",
        "example_text": "For a sorted list of 1,000 items, binary search needs about 10 checks, while linear search may need 1,000.",
        "practice": "Given n = 8, estimate whether linear or binary search needs fewer comparisons in the worst case.",
        "checklist": [
            "Can I name the worst-case complexity of each algorithm?",
            "Do I know why binary search needs sorted input?",
            "Do I understand that O(n^2) grows faster than O(n)?",
        ],
    },
}

SS_DIAGNOSTIC = [
    _question("ss_d1", "ss_linear", "How does linear search find a target value?",
              [("A", "By checking each element in order"), ("B", "By jumping to the middle element first"),
               ("C", "By sorting the list before searching"), ("D", "By swapping adjacent elements")],
              "A", "Linear search scans elements one by one until it finds the target or reaches the end.", 1),
    _question("ss_d2", "ss_binary", "What must be true before using binary search?",
              [("A", "The list must be sorted"), ("B", "The list must contain only even numbers"),
               ("C", "The list must be unsorted"), ("D", "The list must have duplicate values")],
              "A", "Binary search relies on order; it only works correctly when the input list is sorted.", 1),
    _question("ss_d3", "ss_bubble", "What does bubble sort do during each pass?",
              [("A", "Compares adjacent elements and swaps if out of order"),
               ("B", "Selects the minimum element from the whole list"),
               ("C", "Splits the list into two sorted halves"), ("D", "Checks only the middle element")],
              "A", "Bubble sort repeatedly compares adjacent pairs and swaps them when they are in the wrong order.", 1),
    _question("ss_d4", "ss_selection", "What does selection sort select in each pass?",
              [("A", "The minimum element in the unsorted portion"), ("B", "The first adjacent pair to swap"),
               ("C", "The middle element of the list"), ("D", "A random element to move")],
              "A", "Selection sort finds the minimum value in the unsorted portion and places it in the next sorted position.", 1),
    _question("ss_d5", "ss_complexity", "Which has better worst-case time complexity on a sorted list?",
              [("A", "Binary search, O(log n)"), ("B", "Linear search, O(log n)"),
               ("C", "Binary search, O(n^2)"), ("D", "Linear search, O(1)")],
              "A", "Binary search halves the search range, giving O(log n), which is better than linear search's O(n).", 2),
    _question("ss_d6", "ss_binary", "In binary search, if the target is larger than the middle element, what happens next?",
              [("A", "Search the right half"), ("B", "Search the left half"),
               ("C", "Swap the middle with the target"), ("D", "Restart from the first element")],
              "A", "In a sorted list, values larger than the middle can only be in the right half.", 2),
    _question("ss_d7", "ss_bubble", "After one complete bubble sort pass, where is the largest unsorted element?",
              [("A", "In its correct position at the end of that pass"), ("B", "Always at index 0"),
               ("C", "In the middle of the list"), ("D", "It is removed from the list")],
              "A", "Each bubble sort pass swaps adjacent out-of-order elements, moving the largest unsorted value to the end.", 2),
    _question("ss_d8", "ss_selection", "How many swaps does selection sort typically make per pass?",
              [("A", "One swap to place the minimum"), ("B", "One swap for every comparison"),
               ("C", "No swaps at all"), ("D", "Two swaps for every element")],
              "A", "Selection sort identifies the minimum in the unsorted portion, then makes one swap to place it correctly.", 3),
]

SS_PRACTICE = [
    _question("ss_p1", "ss_linear", "When does linear search stop early?",
              [("A", "When it finds the target value"), ("B", "When it reaches the middle element"),
               ("C", "Only after checking every element"), ("D", "When the list is sorted")],
              "A", "Linear search can stop as soon as it finds the target; otherwise it continues to the end.", 1),
    _question("ss_p2", "ss_binary", "Why can't binary search be used reliably on an unsorted list?",
              [("A", "Halving depends on the list being ordered"), ("B", "It requires swapping adjacent elements"),
               ("C", "It can only search for the minimum value"), ("D", "It always starts at the last element")],
              "A", "Binary search discards half the list based on order; if the list is unsorted, that decision can be wrong.", 1),
    _question("ss_p3", "ss_bubble", "What indicates that bubble sort can finish early?",
              [("A", "A pass with no swaps"), ("B", "A pass with exactly one comparison"),
               ("C", "The minimum element is at the end"), ("D", "The list length is odd")],
              "A", "If a complete pass makes no swaps, adjacent elements are already in order and the list is sorted.", 2),
    _question("ss_p4", "ss_selection", "In selection sort, where is the selected minimum placed?",
              [("A", "At the current position of the sorted portion"), ("B", "At the end of the list always"),
               ("C", "At the middle index"), ("D", "In a separate output list only")],
              "A", "After finding the minimum in the unsorted portion, selection sort swaps it into the current front position.", 2),
    _question("ss_p5", "ss_complexity", "Which algorithm is typically O(n^2) in the worst case?",
              [("A", "Bubble sort"), ("B", "Binary search"), ("C", "Linear search"), ("D", "Checking one element")],
              "A", "Bubble sort uses repeated passes with adjacent comparisons, giving worst-case O(n^2) growth.", 2),
    _question("ss_p6", "ss_linear", "What is the worst case for linear search on a list of n elements?",
              [("A", "It checks all n elements"), ("B", "It checks only 1 element"),
               ("C", "It checks log n elements"), ("D", "It checks n^2 elements")],
              "A", "If the target is absent or last, linear search must compare against every element: O(n).", 2),
    _question("ss_p7", "ss_binary", "For [2, 4, 6, 8, 10], searching for 8 checks which middle first?",
              [("A", "6 at index 2"), ("B", "8 at index 3"), ("C", "2 at index 0"), ("D", "10 at index 4")],
              "A", "With lo=0 and hi=4, mid is 2, so binary search compares target 8 with middle value 6 first.", 3),
    _question("ss_p8", "ss_complexity", "For a large sorted list, why is binary search preferred over linear search?",
              [("A", "It reduces comparisons by halving the range"), ("B", "It works on unsorted data too"),
               ("C", "It sorts the list while searching"), ("D", "It always checks every element once")],
              "A", "Binary search's O(log n) behavior means far fewer comparisons than linear search's O(n) on large sorted lists.", 3),
]


# ---------------------------------------------------------------------------
# Central topic registry
# ---------------------------------------------------------------------------

TOPICS = {
    "recursion": {
        "name": "Recursion",
        "description": "Self-calling functions, base cases, tracing and the call stack.",
        "icon": "↻",
        "concepts": CONCEPTS,
        "diagnostic_questions": DIAGNOSTIC_QUESTIONS,
        "practice_questions": PRACTICE_QUESTIONS,
    },
    "arrays": {
        "name": "Arrays",
        "description": "Ordered storage, indexing, insertion, searching and complexity.",
        "icon": "▦",
        "concepts": ARR_CONCEPTS,
        "diagnostic_questions": ARR_DIAGNOSTIC,
        "practice_questions": ARR_PRACTICE,
    },
    "linked_lists": {
        "name": "Linked Lists",
        "description": "Nodes, pointers, traversal, insertion and deletion.",
        "icon": "⛓",
        "concepts": LL_CONCEPTS,
        "diagnostic_questions": LL_DIAGNOSTIC,
        "practice_questions": LL_PRACTICE,
    },
    "stacks": {
        "name": "Stacks",
        "description": "LIFO behaviour, push, pop, peek and stack applications.",
        "icon": "⇅",
        "concepts": STACK_CONCEPTS,
        "diagnostic_questions": STACK_DIAGNOSTIC,
        "practice_questions": STACK_PRACTICE,
    },
    "queues": {
        "name": "Queues",
        "description": "FIFO behaviour, enqueue, dequeue, front/rear and applications.",
        "icon": "⇆",
        "concepts": QUEUE_CONCEPTS,
        "diagnostic_questions": QUEUE_DIAGNOSTIC,
        "practice_questions": QUEUE_PRACTICE,
    },
    "searching_sorting": {
        "name": "Searching and Sorting",
        "description": "Linear and binary search, bubble/selection sort and complexity.",
        "icon": "⚙",
        "concepts": SS_CONCEPTS,
        "diagnostic_questions": SS_DIAGNOSTIC,
        "practice_questions": SS_PRACTICE,
    },
}


def _validate_topic_registry():
    """Fail fast if a topic bank is incomplete or academically malformed."""
    for key, info in TOPICS.items():
        concepts = info["concepts"]
        for stage in ("diagnostic_questions", "practice_questions"):
            questions = info[stage]
            ids = [q["id"] for q in questions]
            if len(questions) < 8 or len(set(ids)) != len(ids):
                raise RuntimeError("Topic %s has an invalid %s bank." % (key, stage))
            if set(q["category"] for q in questions) != set(concepts):
                raise RuntimeError("Topic %s %s does not cover every concept." % (key, stage))
            for question in questions:
                options = {option["key"] for option in question["options"]}
                if options != set(VALID_KEYS):
                    raise RuntimeError("Question %s needs four A-D options." % question["id"])
                if question["answer"] not in VALID_KEYS:
                    raise RuntimeError("Question %s has an invalid answer." % question["id"])
                if not question["explanation"].strip():
                    raise RuntimeError("Question %s has no explanation." % question["id"])
                if question["difficulty"] not in (1, 2, 3):
                    raise RuntimeError("Question %s has an invalid difficulty." % question["id"])


_validate_topic_registry()


def valid_topic(topic):
    return str(topic or "").strip().lower() in TOPICS


def topic_info(topic=DEFAULT_TOPIC):
    key = str(topic or DEFAULT_TOPIC).strip().lower()
    if key not in TOPICS:
        raise ValidationError("Invalid topic. Choose a supported topic.")
    return TOPICS[key]


def topic_name(topic=DEFAULT_TOPIC):
    return topic_info(topic)["name"]


def list_topics():
    return [dict(info, key=key) for key, info in TOPICS.items()]


def topic_concepts(topic=DEFAULT_TOPIC):
    return topic_info(topic)["concepts"]


def topic_category_names(topic=DEFAULT_TOPIC):
    return {key: value["name"] for key, value in topic_concepts(topic).items()}


# ---------------------------------------------------------------------------
# Shared rule engine
# ---------------------------------------------------------------------------

def normalise_student(value):
    """Return a clean, bounded student name, or an empty string."""
    if value is None:
        return ""
    cleaned = "".join(char for char in str(value) if char.isprintable()).strip()
    return cleaned[:MAX_NAME_LENGTH]


def question_bank(stage, topic=DEFAULT_TOPIC):
    info = topic_info(topic)
    if stage == "diagnostic":
        return info["diagnostic_questions"]
    if stage == "practice":
        return info["practice_questions"]
    raise ValidationError("Invalid assessment stage.")


def public_question(question, reason=None, topic=DEFAULT_TOPIC):
    names = topic_category_names(topic)
    data = {
        "id": question["id"],
        "category": question["category"],
        "category_name": names.get(question["category"], question["category"]),
        "question": question["question"],
        "options": question["options"],
        "difficulty": question["difficulty"],
    }
    if reason:
        data["selection_reason"] = reason
    return data


def evaluate_answers(answers, stage, expected_ids=None, topic=DEFAULT_TOPIC):
    """Evaluate a submitted answer set for one topic.

    Rule: every expected question must appear exactly once with a valid option.
    Partial and duplicated submissions are rejected so scores stay comparable.
    """
    bank = question_bank(stage, topic)
    concepts = topic_concepts(topic)
    names = topic_category_names(topic)
    lookup = {q["id"]: q for q in bank}

    if not isinstance(answers, list):
        raise ValidationError("Answers must be a list.")

    ids = list(expected_ids) if expected_ids is not None else [q["id"] for q in bank]
    expected_set = set(ids)
    if not expected_set or not expected_set.issubset(lookup):
        raise ValidationError("This assessment set is not valid.")

    submitted = {}
    for item in answers:
        if not isinstance(item, dict):
            raise ValidationError("Each answer must be an object.")
        qid = str(item.get("id", "")).strip()
        if qid not in lookup:
            raise ValidationError("Unknown question id: %s" % qid[:20])
        if qid not in expected_set:
            raise ValidationError("Question %s is not part of this assessment." % qid)
        if qid in submitted:
            raise ValidationError("Duplicate answer for question %s." % qid)
        selected = str(item.get("answer", "")).strip().upper()
        if selected not in VALID_KEYS:
            raise ValidationError("Please answer every question before submitting.")
        submitted[qid] = selected

    missing = [qid for qid in ids if qid not in submitted]
    if missing:
        raise ValidationError("Please answer every question before submitting.")

    category_scores = {
        concept: {"correct": 0, "total": 0} for concept in concepts
    }
    explanations = []
    score = 0

    for qid in ids:
        question = lookup[qid]
        selected = submitted[qid]
        is_correct = selected == question["answer"]
        concept = question["category"]
        category_scores[concept]["total"] += 1
        if is_correct:
            score += 1
            category_scores[concept]["correct"] += 1
        explanations.append({
            "question_id": qid,
            "category": concept,
            "category_name": names[concept],
            "difficulty": question["difficulty"],
            "question": question["question"],
            "selected": selected,
            "correct_answer": question["answer"],
            "is_correct": is_correct,
            "explanation": question["explanation"],
        })

    total = len(ids)
    return {
        "stage": stage,
        "topic": topic,
        "topic_name": topic_name(topic),
        "score": score,
        "total": total,
        "percentage": round(score / total * 100),
        "category_scores": category_scores,
        "explanations": explanations,
    }


def find_question(stage, question_id, topic=DEFAULT_TOPIC):
    """Return a question from a topic/stage bank by id, or None when unknown."""
    qid = str(question_id or "").strip()
    for question in question_bank(stage, topic):
        if question["id"] == qid:
            return question
    return None


def check_answer(stage, question_id, selected, topic=DEFAULT_TOPIC):
    """Evaluate one answer without persisting it (practice feedback only)."""
    qid = str(question_id or "").strip()
    question = find_question(stage, qid, topic)
    if question is None:
        raise ValidationError("Unknown question id.")
    key = str(selected or "").strip().upper()
    if key not in VALID_KEYS:
        raise ValidationError("Choose an answer first.")
    return {
        "question_id": qid,
        "topic": topic,
        "selected": key,
        "is_correct": key == question["answer"],
        "correct_answer": question["answer"],
        "explanation": question["explanation"],
    }


def identify_weak_concepts(category_scores, threshold=PROFICIENCY_THRESHOLD):
    """Concepts with accuracy below the proficiency threshold are weak."""
    candidates = []
    for concept, values in category_scores.items():
        total = values.get("total", 0)
        if not total:
            continue
        accuracy = values["correct"] / total
        if accuracy < threshold:
            candidates.append((accuracy, concept))
    candidates.sort(key=lambda pair: (pair[0], pair[1]))
    return [concept for _, concept in candidates]


def build_recommendations(weak_concepts, topic=DEFAULT_TOPIC):
    """Turn weak concepts into concrete, explainable learning interventions."""
    concepts = topic_concepts(topic)
    result = []
    for concept in weak_concepts:
        if concept not in concepts:
            continue
        content = concepts[concept]
        result.append({
            "category": concept,
            "name": content["name"],
            "title": "Strengthen " + content["short"],
            "method": "Explanation → example → guided practice",
            "explanation": content["explanation"],
            "example": content["example_text"],
            "example_code": content["example_code"],
            "key_terms": content["key_terms"],
            "checklist": content["checklist"],
            "practice": content["practice"],
        })
    return result


def select_practice_questions(weak_concepts, concept_accuracy=None, limit=6, topic=DEFAULT_TOPIC):
    """Select practice using a deterministic difficulty rule.

    - accuracy < 0.50 -> start with difficulty 1 (rebuild the idea)
    - 0.50 <= accuracy < threshold -> start with difficulty 2 (apply the idea)
    - no weak concepts -> mixed review, easiest question from each concept
    Up to two questions are taken per weak concept. Unrelated concepts are only
    added when there are no weak concepts (mixed review).
    """
    concept_accuracy = concept_accuracy or {}
    concepts = topic_concepts(topic)
    names = topic_category_names(topic)
    bank = question_bank("practice", topic)
    weak_concepts = [c for c in weak_concepts if c in concepts]
    selected = []
    seen = set()

    def add(question, reason):
        if question["id"] in seen or len(selected) >= limit:
            return
        seen.add(question["id"])
        selected.append(public_question(question, reason, topic=topic))

    if weak_concepts:
        for concept in weak_concepts:
            accuracy = concept_accuracy.get(concept)
            if accuracy is None:
                start_difficulty = 2
            elif accuracy < 0.5:
                start_difficulty = 1
            else:
                start_difficulty = 2
            candidates = [q for q in bank if q["category"] == concept]
            ordered = sorted(candidates, key=lambda q: (abs(q["difficulty"] - start_difficulty), q["difficulty"], q["id"]))
            for question in ordered[:2]:
                add(question, "Weak concept: %s (starting at difficulty %d)" % (names[concept], start_difficulty))
    else:
        for concept in concepts:
            candidates = sorted(
                [q for q in bank if q["category"] == concept],
                key=lambda q: (q["difficulty"], q["id"]),
            )
            if candidates:
                add(candidates[0], "Mixed review: no concept below threshold")

    # Top-up is only used for a mixed review. A weak-concept set stays focused:
    # adding unrelated questions would dilute the intervention.
    if not weak_concepts and len(selected) < limit:
        ordered_rest = sorted(bank, key=lambda q: (q["difficulty"], q["id"]))
        for question in ordered_rest:
            add(question, "Top-up review")

    return selected[:limit]


def calculate_progress(attempts, topic=DEFAULT_TOPIC):
    """Compare the first diagnostic with the latest practice attempt."""
    topic_attempts = [a for a in attempts if a.get("topic", DEFAULT_TOPIC) == topic]
    diagnostics = [a for a in topic_attempts if a["stage"] == "diagnostic"]
    practices = [a for a in topic_attempts if a["stage"] == "practice"]
    first = diagnostics[0] if diagnostics else None
    latest = practices[-1] if practices else None

    comparison = None
    if first and latest:
        delta = latest["percentage"] - first["percentage"]
        comparison = {
            "initial_percentage": first["percentage"],
            "latest_percentage": latest["percentage"],
            "point_change": delta,
            "relative_change": round(delta / first["percentage"] * 100, 1) if first["percentage"] else None,
            "direction": "improved" if delta > 0 else ("declined" if delta < 0 else "steady"),
            "message": (
                "Your practice score is %d percentage points %s than your first diagnostic."
                % (abs(delta), "higher" if delta > 0 else ("lower" if delta < 0 else "the same as"))
            ),
        }

    concepts = topic_concepts(topic)
    concept_rows = []
    for concept, content in concepts.items():
        diag_values = first["category_scores"].get(concept, {"correct": 0, "total": 0}) if first else {"correct": 0, "total": 0}
        prac_values = latest["category_scores"].get(concept, {"correct": 0, "total": 0}) if latest else {"correct": 0, "total": 0}
        diag_pct = round(diag_values["correct"] / diag_values["total"] * 100) if diag_values["total"] else None
        prac_pct = round(prac_values["correct"] / prac_values["total"] * 100) if prac_values["total"] else None
        if diag_pct is None:
            status = "not_assessed"
        elif prac_pct is None:
            status = "practice_pending"
        elif diag_pct < PROFICIENCY_THRESHOLD * 100 and prac_pct >= PROFICIENCY_THRESHOLD * 100:
            status = "mastered"
        elif prac_pct > diag_pct:
            status = "improving"
        elif prac_pct < diag_pct:
            status = "declined"
        else:
            status = "steady"
        concept_rows.append({
            "concept": concept,
            "name": content["name"],
            "short": content["short"],
            "diagnostic_percentage": diag_pct,
            "practice_percentage": prac_pct,
            "point_change": (prac_pct - diag_pct) if (diag_pct is not None and prac_pct is not None) else None,
            "status": status,
            "was_weak": bool(first and concept in first.get("weak_areas", [])),
        })

    return {
        "topic": topic,
        "comparison": comparison,
        "concepts": concept_rows,
        "attempt_count": len(topic_attempts),
        "diagnostic_count": len(diagnostics),
        "practice_count": len(practices),
    }


def topic_summaries(attempts):
    """Compact per-topic comparison used by the dashboard topic selector."""
    summaries = []
    for key, info in TOPICS.items():
        summary = calculate_progress(attempts, key)
        topic_attempts = [a for a in attempts if a.get("topic", DEFAULT_TOPIC) == key]
        diagnostics = [a for a in topic_attempts if a["stage"] == "diagnostic"]
        practices = [a for a in topic_attempts if a["stage"] == "practice"]
        recent = (practices or diagnostics)
        summaries.append({
            "topic": key,
            "topic_name": info["name"],
            "attempt_count": summary["attempt_count"],
            "diagnostic_count": summary["diagnostic_count"],
            "practice_count": summary["practice_count"],
            "latest_percentage": recent[-1]["percentage"] if recent else None,
            "comparison": summary["comparison"],
        })
    return summaries
