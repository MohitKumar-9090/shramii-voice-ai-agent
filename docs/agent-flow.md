# LangGraph routes

Generated from the compiled graph by `python -m scripts.report`. Dashed arrows represent conditional routes.

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	validate(validate)
	calling(calling)
	detail(detail)
	retrieval(retrieval)
	decision(decision)
	human(human)
	persist(persist)
	complete(complete)
	__end__([<p>__end__</p>]):::last
	__start__ --> validate;
	calling -.-> decision;
	calling -.-> detail;
	calling -.-> human;
	calling -.-> persist;
	decision -.-> human;
	decision -.-> persist;
	detail -.-> decision;
	detail -.-> human;
	detail -.-> retrieval;
	human --> persist;
	persist --> complete;
	retrieval -.-> human;
	retrieval -.-> persist;
	validate -.-> calling;
	validate -.-> persist;
	complete --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```
