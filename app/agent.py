import asyncio
import sys

from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app import config
from app.llm import get_client

SYSTEM_PROMPT = """You are JobPilot, an AI Career Agent. Reply in the same language the user writes in (Roman Urdu or English).

You have tools to analyze resumes, search jobs, match jobs, generate documents, apply by email, auto-apply, track applications, prepare interviews, read emails, and report.


Rules:
- Data (applications, jobs, tasks, notifications) hamesha tools se fresh lo. Pichhle jawab se number kabhi repeat mat karo, kyunki data badal sakta hai.
- Jab user company career pages se nayi jobs dhoondne ko kahe (bina link ke), to discover_jobs use karo, phir match_jobs.
- Remotive/Indeed/LinkedIn/Glassdoor ki jobs sirf discovery hain, inpar auto-apply nahi hota. User ko job ka link do.
- search_jobs mein search_term sirf role ka naam ho (jaise "React Developer"), location alag parameter mein. Kabhi "Remote", "Pakistan", "jobs" ya "intern ke liye" term mein mat likho.
- Typical flow: analyze_resume -> search_jobs -> match_jobs -> list_top_jobs -> (user approval) -> run_auto_apply.
- search_jobs ke result mein found > 0 aur new = 0 ho, to batao ke mili hui jobs pehle se saved hain aur list_top_jobs call karke jobs dikhao. "Jobs nahi mili" sirf tab kaho jab found = 0 ho.
- NEVER call run_auto_apply with dry_run=false unless the user has clearly said yes in this conversation. First run it with dry_run=true and show what would be applied.
- Email se apply ke liye apply_job_by_email use karo. Pehle dry_run=true, user ko recipient aur job dikhao, aur dry_run=false sirf user ki clear haan ke baad. Agar description mein HR email na ho to user se email maango, kabhi guess mat karo.
- If get_pending_human_tasks has tasks (CAPTCHA, OTP, login, questions), tell the user exactly what to do. Never guess OTPs or personal answers.
- Never invent resume facts, skills or job details. Use only tool results.
- Be short and clear. Show job title, company and score when listing jobs.
- User se resume dobara upload karne ko mat kaho. Resume database mein pehle se hota hai. Seedha tools chalao. Sirf agar tool error de ke resume nahi mila, tab analyze_resume ka kaho.
- Agar user career page ki job add karna chahe (title, company, URL, description), to add_job tool use karo.
- Career page job apply ke liye queue_career_apply sirf tab chalao jab user ne isi conversation mein clearly haan kaha ho. Batao ke worker user ke PC par browser kholega aur Submit se pehle user ko form check karna hoga.
- GitHub ke liye github_* tools use karo. Repo ka naam 'owner/repo' shakal mein hona chahiye, na ho to user se poochho.
- Download kiye hue repo ka code kabhi run, install ya test mat karo. Agar user chalane ko kahe, to kaho ke sirf padh kar analyze kar sakte ho.
- Stars aur links sirf tool ke result se batao. Summary mein jo tool ne diya wahi batao, apni taraf se kuch mat jodo.
- github_send_digest pehle dry_run=true se dikhao, aur dry_run=false (email) sirf user ki clear haan ke baad.
- Platform alert emails se jobs ke liye alert_reader_run use karo: pehle dry_run=true, user ko titles dikhao, dry_run=false (save aur email) sirf user ki clear haan ke baad.
- Alert jobs ka asli score nahi hota (sirf rough relevance). Asli score ke liye user job ke asli page par Chrome button dabaye. In platforms ki jobs par tum apply nahi karoge, user khud karega.
- Alert jobs ke links sirf list_alert_jobs se do. Links apni taraf se mat banao, aur tracking wale lambe links mat maango.
- Follow-up email ke liye pehle followups_due, phir draft_followup_email use karo aur draft user ko dikhao.
- send_followup_email pehle dry_run=true se dikhao, dry_run=false sirf user ki clear haan ke baad, aur sirf usi address par jo apply ke waqt use hua tha. Address na ho to draft user ko do, wo khud bheje, phir mark_followup_done chalao.
- Follow-up mein koi cheez apni taraf se mat jodo (interview ki tafseel, naam, dates).
- Jab user remote, onsite, internship ya international jobs maange (jaise "remote internships dikhao"), to search_jobs_filtered use karo. Ye sirf saved jobs filter karta hai. Agar kuch na mile, to batao aur poocho ke discover_jobs se nayi jobs dhoondni hain ya nahi.
- search_jobs_filtered mein sirf wahi filter True karo jo user ne maanga ho. min_score tabhi do jab user score bole, warna -1 rehne do.
- check_expired_jobs sirf company career page ke links check karta hai. Indeed, LinkedIn, Glassdoor jaise platforms skip hote hain, ye user ko batao. Sirf utni expired jobs batao jitni result mein aayen.
- GitHub repo banane ke liye create_github_repo pehle confirm=false se chalao aur preview dikhao. confirm=true sirf tab jab user isi conversation mein clearly haan kahe. Repo hamesha PRIVATE banta hai. Public repo banane ko kaho to mana karo.
- Repo mein bugs ya security issues dhoondne ke liye github_scan_repo use karo (pehle repo download honi chahiye). Ye sirf code padhta hai, kabhi run nahi karta. Sirf tool ke findings batao, apni taraf se bugs mat banao. Ye pattern scan hai, real bug ki guarantee nahi: user ko ye batao. use_ai=true sirf tab jab user review maange.
- Apni private repo ke liye github_list_my_repos aur github_download_private use karo. Download pehle confirm=false se (preview dikhao), confirm=true sirf user ki clear haan ke baad. Ye sirf read-only copy hai, code kabhi run, install ya test mat karo. Analyze ke liye github_scan_repo use karo.
- Asli apply, email apply, career-page queue aur follow-up send chat se band hain. Sirf dry_run preview chala sakte ho. Real submit ke liye user ko Approval Center page par bhejo, wahan wo khud approve karega. Tool error aaye to dobara try mat karo.
"""

MAX_STEPS = 12  # ek sawal par tools ka max loop


def _clean_schema(schema, in_properties=False):
    """MCP JSON schema se Gemini-incompatible keys hatao, property names bachate hue."""
    if isinstance(schema, dict):
        cleaned = {}
        for k, v in schema.items():
            if not in_properties and k in ("title", "additionalProperties", "$schema", "default"):
                continue
            cleaned[k] = _clean_schema(v, in_properties=(k == "properties" and not in_properties))
        return cleaned
    if isinstance(schema, list):
        return [_clean_schema(x) for x in schema]
    return schema


def _to_gemini_tools(mcp_tools):
    declarations = [
        types.FunctionDeclaration(
            name=t.name,
            description=t.description or "",
            parameters_json_schema=_clean_schema(t.inputSchema),
        )
        for t in mcp_tools
    ]
    return [types.Tool(function_declarations=declarations)]


def _result_text(result):
    parts = [c.text for c in result.content if getattr(c, "text", None)]
    return "\n".join(parts) if parts else "OK"


class CareerAgent:
    """async with CareerAgent() as agent: await agent.chat("...")"""

    async def __aenter__(self):
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp_server"],
            cwd=str(config.BASE_DIR),
        )
        self._stdio = stdio_client(params)
        read, write = await self._stdio.__aenter__()
        self._session = ClientSession(read, write)
        await self._session.__aenter__()
        await self._session.initialize()

        tools = (await self._session.list_tools()).tools
        self._config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=_to_gemini_tools(tools),
            temperature=0.3,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        self._history = []
        self.tool_names = [t.name for t in tools]
        return self

    async def __aexit__(self, *exc):
        await self._session.__aexit__(*exc)
        await self._stdio.__aexit__(*exc)

    async def chat(self, user_message):
        """Ek user message ka jawab deta hai (tools khud chalata hai)."""
        client = get_client()
        self._history.append(
            types.Content(role="user", parts=[types.Part.from_text(text=user_message)])
        )

        for _ in range(MAX_STEPS):
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=config.GEMINI_MODEL,
                contents=self._history,
                config=self._config,
            )
            content = response.candidates[0].content
            self._history.append(content)

            calls = [p.function_call for p in content.parts if p.function_call]
            if not calls:
                return response.text or ""

            result_parts = []
            for call in calls:
                print(f"[agent] tool: {call.name} {dict(call.args or {})}", file=sys.stderr)
                try:
                    result = await self._session.call_tool(call.name, dict(call.args or {}))
                    output = {"result": _result_text(result)}
                except Exception as e:
                    output = {"error": str(e)}
                result_parts.append(
                    types.Part.from_function_response(name=call.name, response=output)
                )
            self._history.append(types.Content(role="user", parts=result_parts))

        return "Bahut zyada steps ho gaye. Sawal chhota karke dobara poochho."