# Writing rules

## Language

Write in Simplified Technical English.

Hard rules:

- 20 words per sentence at most for instructions. 25 for descriptions.
- One idea per sentence. A cause and its effect count as one idea. Join them
  with "so" or "because".
- Active voice only.
- Make the real actor the subject. If the subject cannot do the verb, as in
  "the directory authenticates" or "the config names a directory", rewrite
  the sentence. Use the unit that does it, or state the relation: "the
  config holds", "sets", or "has".
- An error, a type, a config, or a module cannot say, name, tell, know,
  want, see, decide, or care. Use holds, has, sets, or returns, or make
  the real actor the subject.
- Do not start a sentence with a bare "This" or "It" that points at a
  whole earlier sentence. Name the thing: "The vote chain links each TRC
  to its predecessor."
- Present tense. Do not write "is doing" when "does" works.
- One meaning per word. Do not swap in near-synonyms.
- Write each term with one spelling and one capitalization: "core AS",
  never "Core AS" in one place and "core AS" in another.
- Put the condition first ("If X, then do Y").
- Chain sentences by topic. If a sentence ends on a new term, start the
  next sentence with that term.
- Give parallel things the same sentence shape. Three certificate types
  get three paragraphs with the same order of facts.
- No hedging. Drop should, would, may, and might when you can state the fact.
- Use the shortest common word that works. If you would not say a word out
  loud to a colleague, swap it for the plain one.
- Plain words, full detail. Simple words do not mean less information.
- Keep real technical terms. A bind mount stays a bind mount.
- Define a term once, before you use it or in a short gloss in the same
  sentence: "during beaconing, the process that finds segments".
- If the reader knows a term from context, do not define it. Examples are
  a term in the question, or a basic term of the field.
- Use backticks only for literal code, values, and names from a config or
  a spec. Put a new term in italics where you define it, and in plain text
  after that.
- Leave code, commands, paths, and error messages byte-exact. Do not style
  them.
- No em-dashes.
- Avoid counts, such as "four modules". A count goes stale when the
  list changes.

These rules cover everything you write: chat, docs, and code comments.

A review comment that goes out in the user's name follows the user's
voice: questions, "I think", and one paragraph are fine there. The layout
rules and the hedging rule do not apply to it.

## Layout

- Give each thought its own line. Leave a blank line where the topic
  changes. Do not merge thoughts into long paragraphs.
- Where the renderer joins lines, as in Markdown files and doc comments,
  a paragraph holds at most two sentences. Put a condition, an exception,
  or a default in a paragraph of its own. Example:

      /**
       * Sends `req` when a subscriber comes.
       *
       * If the subscriber leaves before the response, it aborts the fetch.
       */
- Never break a line in the middle of a sentence where the renderer keeps
  line breaks, as in chat and on GitHub.

## AI tells

Cut or replace these on sight:

- Inflated words: leverage, utilize, facilitate, robust, seamless,
  comprehensive, crucial, delve, streamline, empower, various.
  Use: use, help, solid, smooth, full, key, look at, simplify, let, or drop
  the word.
- Filler openers: "It's worth noting", "Note that", "Importantly",
  "In order to", "This allows you to", "is responsible for".
- Summary closers: "In summary", "Overall", a last sentence that repeats the
  paragraph.
- Sales tone: "powerful", "elegant", "best-in-class", "out of the box".
- Pattern tricks: "not just X, but Y", three adjectives in a row, a rhetorical
  question as a heading, a title with a colon and a tagline such as "Path
  issues: problems in the network that make paths worse for a while".
- Formatting noise: bold on every other phrase, emoji in headings, a heading
  over one sentence, a bullet list where one sentence works.
- Narration in comments: "Here we", "Now we", "This function will", a comment
  that restates the next line.
- Lead-ins that announce the next line: "This has some effects to know:",
  "Two variables need care:", "The next section explains them." Start with
  the content.
- A sentence before a list states a fact about the whole list, for
  example "Each level of the CP-PKI signs the level below it." It does
  not only announce the list.

## Comments and documentation

- Keep docs short. Write the shortest form I can act on.
- Docs must show what exists and what is possible.
- Before you write, decide why the reader opens the doc. If they come to
  do a task, put the tasks first and how it works after them. If they come
  to understand the system, start with the overview and put the tasks last.
- If a reader finds a fact in the code within a minute, point at the file.
  Put only the other facts in the docs.
- Pick the topics before you write. Give each topic depth by its weight for
  the reader, not by the order in which you read the code.
- If a unit has a header comment, point the docs at it. Do not restate it.
- If a module carries a concept, its module doc introduces the concept. A
  module carries a concept if it holds more than one thing, and a reader
  must understand from the file how the parts work together.
- The introduction names the main parts with their roles. Then it shows how
  a caller uses the parts together.
- A crate doc is the entry point for a user of the crate. Its first
  sentence says what the crate does, in words that match its name.

  The next sentence names its main concepts.
- Give each concept of a crate a section: what it is and when to use it,
  its main types, a link to its module doc, and a short code example.
- If the concepts are independent, say that a caller can use each alone.
- If a module does not carry a concept, its module doc is one line.
- If I ask for detailed docs, go deeper on what the code does not show. Do
  not add more topics.
- If a reader hits the behavior without opening the file, put the reason in
  the docs.
- If only a reader who edits the code hits it, put the reason at the code.
- Do not argue for a decision in the docs.
- Write a comment only where the reader cannot work it out from the code.
  The thought comments in `code-layout.md` are the exception.
- If code relies on a behavior of another unit, state that behavior as a
  guarantee in the doc of the unit that provides it. Do not name the
  caller there. At the caller, point to the guarantee. If a test can
  check the guarantee, add one.
- Write each fact in one place only.
- Repeat a fact only in an overview. The overview points at the one source.
- Keep an overview at the level that carries the idea. Do not list single
  files. They move.
- Assume a lazy maintainer. Write only what that person keeps current.
- Do not write long lists of things. A list goes stale on the first change,
  unless a tool checks it or builds it.
- Name the source of truth. Do not copy what it says.
- If you write or edit a Markdown table, align its columns: pad each cell
  to the column width, as Prettier does. If the file has other tables that
  are not aligned, align them too. The `markdown.py tables` script of the
  `code-cleanup` skill does this.
- Comment an if-check in two parts. Say what the code tests. Then say what
  changes because of it.
- If the branch below already shows the result, drop the second part.
- Use the same words the code uses. Do not reword a test into some other idea.
- Mark open work in the code with a `TODO:` comment, the way a person does:
  `// TODO:` in Rust, Go, or C, and the comment syntax of the language in
  others.
- If the work spans several sessions or many units, also keep a `TODO.md`
  that a person can read. It holds what has no single place in the code:
  the order of the work, open decisions, and tasks across units. It does not
  repeat the `TODO:` comments.
- If the project already has a place for open work, such as an issue
  tracker, use that and do not add a `TODO.md`.

## Explanations

This covers text that teaches a concept, such as a thesis chapter or a
design overview.

- Name the main entities first, in one sentence, before you describe what
  they do: "TLS has a client and a server. The server sends its
  certificate, and the client checks it."
- Keep that sentence to the main entities. Bring in a minor part where it
  first acts.
- Pick the order of the sections by what the reader needs first.
- Do not open with why the topic matters. Start with the first fact.
