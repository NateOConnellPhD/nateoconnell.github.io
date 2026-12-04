---
example: false
published: true
date: 2026-12-03
tags:
  - LLM
  - AI
  - ChatGPT
  - Claude
  - Research
  - Philosophy
comments: true
title: "Why Mathematical Intelligence Is Not Enough: LLMs and Scientific Discovery"
cover: /assets/images/editor-e8bf26e0-0a72-4686-a688-0896d74e0d8e.jpg
description: LLMs are solving some of the hardest mathematical problems in history, yet they routinely answer the wrong scientific questions correctly. Drawing on my experience doing applied statistics and developing statistical methods and theory with AI, I explore why mathematical reasoning and scientific discovery require different forms of intelligence, and why the distinction matters for the future of research.
---
I use large language models (LLMs) every day. I have subscriptions to both Claude and ChatGPT, and I use their frontier models for everything from mundane tasks like "How much salt should I use, in grams, to brine my 6-pound brisket flat before smoking it?" to using Codex to build my own weightlifting app for iOS. ChatGPT walked me through bleeding my hydraulic disc brakes on my gravel bike for the first time. For my work, I use them to help with programming, edit my writing, workshop research ideas, work through mathematical proofs, and plenty more. This post was edited by AI. It was not written by AI. I typed this up myself, every portion, the structure, the order, the substance, all myself in a stream of conscious thought. I gave it to ChatGPT. It fixed typos. Edited for clarity, provided correct historical context for some of the stuff discussed and generated figures that I directed it to. 

Now, I don't pretend to be the most sophisticated AI user out there, but I'm probably more involved than most. I delegate tasks to agents, use different models for different purposes, set up sandboxes, and have built my own applications using APIs to access some of the most capable models available. The very website you're reading this on has an OpenAI-powered chat interface built into its private editor with access to Git. I can modify the website, change layouts, edit content, and develop new features through a chat box I built myself. Needless to say, I've embraced LLMs for the tools they are into my everyday life. 

I'd like to think I have a reasonably good understanding of what frontier LLMs are and are not capable of as of December 2026 at the time of this post.

## The Riemann hypothesis

Last month, mathematician Levent Alpöge announced that, working with Claude, he had discovered a proof of the Riemann hypothesis (RH). The announcement sparked considerable discussion on X, Reddit, mathematics forums, and throughout the news. It wasn't even the first announced solution to a Millennium Prize Problem involving AI this year. In September, OpenAI announced a solution to the Navier-Stokes existence and smoothness problem. But the RH is the biggest.

The Riemann hypothesis was posed in 1859 and had remained an open mathematical question for 167 years. Solving it has long been viewed by some as a benchmark for advanced artificial intelligence. The original proof was released as approximately 17 million lines of code in Lean, a formal mathematical proof language/assistant. Although mathematicians are still working to digest the argument, the proof has passed independent formal verification.

It's a remarkable accomplishment. I don't pretend that I fully comprehend all of the nuance of the RH, but being a nerd and having a PhD in Biostatistics, I'd like to think I have some capability of appreciating it. And regardless of if I understand it or not, it is pretty cool to see. But now, much of the discussion surrounding it has been about whether this marks the beginning of artificial general intelligence (AGI), or at least a major turning point in our understanding of AI's intelligence.

I think it's remarkable. I'm less convinced that it represents the turning point many people are making it out to be.

## The funnel

The Millennium Prize Problems are extraordinarily difficult mathematical problems. But there is an important detail about these problems that makes them particularly well suited to the capabilities of advanced LLMs: they have precisely defined endpoints.

We know exactly what needs to be established. A particular mathematical statement must be proved or disproved. That doesn't make finding the answer easy. P versus NP is a precisely stated problem that remains unsolved. But the objective itself is known ahead of time, and a proposed solution can be evaluated against that objective.

Metaphorically, I visualize these problems as a funnel. At the wide end of the funnel is an enormous search space of potential mathematical approaches, intermediate results, connections, and derivations. Many of these paths lead to dead ends. Others may contain pieces of a solution. Somewhere within that search space, assuming a proof exists within the mathematical framework being used, is a path that leads to the narrow end of the funnel.



![A finite set of paths to prove a well-defined assertion](/assets/images/editor-53ebe3e0-548c-4e34-8ddf-79753ca49851.png)

We know where we're trying to go. We just don't know how to get there.

And this is something LLMs are becoming exceptionally good at.

Mathematical derivations operate within a formal system of axioms and rules. There are rules governing what can be manipulated, what conclusions follow from particular statements, and what constitutes a valid argument. LLMs are increasingly capable of operating within these systems. They also have an extraordinary breadth of mathematical knowledge, with the ability to draw on results from areas of mathematics that no individual human could reasonably expect to master in their entirety. They have near immediate encyclopedic access to all mathematics in history, something no human can comprehend all at once. 

Combine that with substantial computational resources and the ability to verify mathematical arguments, and you have an incredibly powerful tool for searching through that funnel.

I think of this as a sort of guided brute-force attack. I don't mean brute force in the naive sense of randomly trying equations until something works. The search is informed by an enormous amount of mathematical knowledge and increasingly sophisticated reasoning. An LLM can pursue a promising direction, derive intermediate results, encounter a dead end, return to an earlier point in the argument, and explore another direction. It can do this repeatedly, drawing on mathematical tools from different fields, all with the same objective in sight.

More compute doesn't guarantee that every mathematical problem can be solved. Nor do I want to diminish the creativity involved in developing a proof or the intellectual contributions of the mathematicians directing these efforts. But having a precisely defined objective, and a mechanism for verifying whether you've reached it, makes this type of search particularly conducive to computational approaches.

It's impressive. Without question.

But I don't think it necessarily means LLMs are close to replacing experts in scientific research.

## Now invert the funnel

Much of scientific research, whether in biology, medicine, statistics, physics, or applied mathematics, operates in a very different way.

We typically begin with a relatively narrow question, often motivated by some practical problem or observation. But we don't necessarily know what the answer should look like. In fact, we may not even fully understand the question we're asking until we've spent considerable time investigating it.

Invert the funnel.

![An open ended solution](/assets/images/editor-25366c62-717b-470d-841c-a7be71bef5b2.png)

We start at the narrow end with our question, and the search space expands as we work through it. Somewhere in that expanding space may be a meaningful solution. There may be several solutions, each with different merits. We don't know how deep into the funnel we need to go. We don't know where, at any particular depth, the answer lies. We don't know how general or specific the answer needs to be. We may not even know whether a satisfactory solution exists. In fact, a solution itself may not even exist, and yet we navigate these paths without knowing that searching for it until we exercise the judgement to stop. 

Research involves discretion. It involves reasoning under uncertainty, making informed guesses, and following intuition that cannot always be expressed as a formal chain of logic. It requires making assumptions and deciding which assumptions are reasonable, which are unnecessary, and which are themselves questions that need to be answered.

It also requires knowing when to stop. A more general result isn't necessarily a more useful result. A more complicated method isn't necessarily a better method. And a mathematically correct answer can be the correct answer to a subtly different question from the one we originally intended to ask.

This distinction isn't exclusive to pure and applied mathematics. Pure mathematicians exercise considerable discretion when developing new theories, formulating conjectures, and deciding which mathematical relationships are worth investigating. Similarly, applied researchers frequently encounter well-defined problems with precise solutions.

What I'm distinguishing is the process of solving a predefined problem from the much more open-ended process of scientific discovery.

And it's in this latter process that I haven't seen anything close to the same rate of progress in LLM capabilities.

## Answering the wrong question correctly

I've used LLMs regularly for years, and I've seen firsthand how dramatically they've improved at programming, mathematical derivations, and strict logical reasoning. The models I use today are far more capable than those I was using even a year ago.

My experience using them in my work -- to do analysis, reason through analysis plans, conduct statistical methodology research and theory development -- has been quite different.

Just last week, I was working through a theoretical problem and trying to establish consistency of a statistical estimator. I had an LLM helping me explore possible approaches to the proof.

It eventually told me it had proved consistency. Except it hadn't.

When I worked through the argument, the algebra was correct. The individual mathematical deductions were largely correct. That is rarely the issue with the models I'm using today. Honestly I can't recall a time when an LLM made an algebraic error.  The problem was that somewhere in the middle of the proof, the LLM encountered a mathematical difficulty it couldn't resolve. Rather than resolving it, it effectively turned it into an assumption and proceeded with the rest of the proof.

That assumption was completely load-bearing and scientifically unreasonable. Establishing something like that assumption was arguably the hardest part of the problem in the first place.

To give a ridiculously simplified analogy, imagine asking an LLM to determine X given the relationship

X + Y = Z.

The LLM responds by assuming Y = 1000 and Z = 1005, derives X = 5, and concludes that it has solved the problem.

Has it made an algebraic error? No. Under its assumptions, X really does equal 5. But where did those assumptions come from? Were they justified? Could we establish them independently? What if determining the relationship between Y and Z was the entire reason we were investigating the problem?

The mathematics is right. The answer is useless.

![](/assets/images/editor-dfead633-1716-4ff7-855c-7d6c0f76c3f3.png)


Obviously, the actual research problem was considerably more complicated than this, but I encounter versions of this behavior constantly. And the more sophisticated the mathematics becomes, the harder it is to recognize when it happens.

I've also had many experiences where an LLM tells me that a particular theoretical result cannot be established, or that we need to fundamentally change the statistical procedure to make the mathematics tractable. I'll redirect it, suggest a different starting point, explain a relationship that I intuitively think exists, and suddenly a new mathematical path opens up.

The LLM often has the mathematical tools needed to investigate that path. What it was missing was the intuition to look there in the first place.

These experiences aren't limited to theoretical statistics. In applied statistical work, LLMs routinely make assumptions about research questions without asking for clarification. They make modeling decisions without adequately considering the scientific context. They propose unnecessarily complicated analyses for relatively simple questions and overly simplistic analyses for complicated ones. Sometimes they'll completely lose sight of the original research objective and confidently produce a sophisticated analysis that answers the wrong question. Sometimes they'll even argue with you when you point it out.

What concerns me most is that these errors rarely look wrong at face value.

## The growing importance of expertise

There is an interesting paradox here. As LLMs become more technically capable, some of their errors become increasingly difficult to recognize.

A few years ago, an LLM might have produced code that didn't run, incorrect algebra, or an obviously inappropriate statistical model. These sorts of errors were relatively easy to identify.

Today, an LLM can produce functioning code, mathematically correct derivations, advanced statistical models, professional-looking figures, and a convincing interpretation of its results. And the entire analysis can still be inappropriate for the scientific question being investigated. This isn't an anomaly. I see it pretty much everyday. 

The devil is in the details. Recognizing those details often requires considerable expertise in the field.

This is particularly concerning to me as a statistician. Before LLMs, researchers without substantial statistical training often needed to collaborate with statisticians because they couldn't perform the necessary analyses themselves.

Now, researchers can ask an LLM to perform sophisticated statistical analyses and receive results that look perfectly reasonable. I worry that some will interpret this as evidence that they no longer need a statistician. In fact, I don't just worry about this hypothetically... I know it's true. I've read it said and argued on Linkedin, X, Reddit...

For the most part, I think the opposite is true.

The ability to perform an analysis was only ever one component of being a statistician. Understanding what analysis should be performed, what assumptions are being made, whether those assumptions are reasonable, and what conclusions can legitimately be drawn from the results are arguably more important. In graduate school someone said statistics is like an art, and I agree with that. Exercise discretion and judgement is part of the job. 

An LLM may be able to fit a complicated statistical model in seconds. But it takes an experienced statistician to recognize when that model shouldn't have been fitted in the first place.

In my experience, LLMs have made tremendous progress in avoiding obvious technical errors. They've made considerably less progress in avoiding these deeper errors of scientific reasoning and judgment. And because their technical capabilities have improved so much, those deeper errors are becoming easier to overlook.

## Augmentation, not substitution

If it hasn't been clear throughout this post, I'm not anti-AI. I use it every day. I think LLMs are among the most powerful tools available to researchers, and I believe we should embrace them. I imagine farmers who were too proud to embrace tractors when they were invented. They got left behind. Or imagine mathematicians who were to proud to use calculators when they were invented, or computer programs later on, and instead stuck to pencil and paper and working things out by hand... they got left behind. I fully believe that this is the case with LLMs. Like it or not, they're here. Learn to use them, or get left behind. 

In the hands of someone with expertise in a particular field, an LLM can substantially improve the efficiency of their work. In my own research, it gives me access to mathematical tools I might otherwise spend days or weeks reading about. It helps me work through tedious derivations, explore alternative approaches, audit proofs, write simulation code, and organize my thoughts. Its a sounding board for ideas. It can do literature searches far faster than me combing through Google scholar. Now in every case, I use it for things I can do myself and understand. But its often the case its far faster to verify the solution to a problem than it is to come up with the solution in the first place. (maybe P doesn't equal NP?)

That gives me more time to think about the parts of research I find most intellectually demanding and interesting. What question am I trying to answer? What statistical quantity should I be investigating? What intuition do I have about its behavior? What assumptions are reasonable? What would a meaningful result look like?

I can pursue more ideas, explore them more thoroughly, and investigate mathematical relationships that might otherwise have been too time-consuming for me to pursue. 

In applied work, I can spend more time investigating potential paths of analysis, analysis plans, sensitivity analyses, etc., rather than spending that time writing a single script to do the first analysis I consider as appropriate. 

My general philosophy is that AI should be used to augment our capabilities, particularly for tasks we could perform ourselves but that AI can perform much more efficiently. And when it allows us to venture beyond our existing knowledge, we should make the effort to understand what it's doing. We shouldn't delegate work that we're incapable of evaluating and then accept the results simply because they look convincing.

AI is here, and it's not going away. We can debate whether its existence is ultimately a net positive or negative for society, but that's a separate discussion. And to be honest, despite my use of it, if I could snap my fingers and make it go away forever, I might. But that's a fantasy. What matters now is understanding how to use it effectively and responsibly.

I expect LLMs will continue to solve increasingly difficult mathematical problems. I also expect that their ability to contribute to open-ended scientific discovery will improve. But I don't think progress in the former necessarily implies equivalent progress in the latter, and I'm not convinced LLMs wont stall on the latter. 

Finding a path through the funnel is an extraordinary intellectual achievement. Navigating the inverted funnel requires something different. It requires deciding which direction is worth pursuing, recognizing when we've taken a wrong turn, and knowing when we've arrived somewhere worth being.

Perhaps LLMs will eventually become exceptional at that, too. I'm, honestly not sure. But based on my experience working with them every day for the last several years, I'm confident we're not there yet, and I don't think they're particularly close.
