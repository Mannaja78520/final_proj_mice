# Project skills in a checkout

Read `config/skills_packs.json` and select the profile that matches the task. For each listed skill, read `.agents/skills/<name>/SKILL.md` and only the references it asks for. If a skill is absent, report it and use the relevant repository rules and checks; do not claim the skill was loaded. Skills never override the user or repository safety rules.

The motion and design skills from [emilkowalski/skills](https://github.com/emilkowalski/skills) are copied at commit `8191efe18fc813cc77854c0b7dc10960d18130fa`; their MIT license is in [EMIL-LICENSE](EMIL-LICENSE). Scripts or browser tools mentioned by a skill must be available in the current environment; copying a skill alone does not install them.

Other entries in `config/skills_packs.json` may require installation from their upstream source. Do not copy account-owned or plugin-bundled skills into this public repository without confirmed redistribution rights.

The `agent-browser` skill is from [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) at commit `8e9f220d597179f9176e1b0c99f569fd2ef40f8e`, under [Apache-2.0](AGENT-BROWSER-LICENSE). The browser CLI is a separate dependency.
