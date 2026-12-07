# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests
import streamlit as st
from pydantic_ai import Agent
# AI-assisted imports for displaying actual tool activity.
from pydantic_ai.messages import ToolCallPart, ToolReturnPart

st.title("Cancer Studies Agent")
st.write("Ask me about cancer studies and trials. I can:")
st.write("- Tell you the organizations conducting studies for leukemia, breast, lung, and prostate cancer")
st.write("- Give you a name and summary for a given cancer type and organization")
st.write("- Find recruiting clinical studies and their locations")
st.write("- Compare studies for two treatments")

baseURL="https://clinicaltrials.gov/api/v2/studies?query.cond="
breastURL="breast+cancer"
lungURL="lung+cancer"
prostateURL="prostate+cancer"
leukemiaURL="leukemia+cancer"
# Your tools go here (You must define your tools before your agent!):
def cancerStudies(cancerTypes:list)->dict:#list allows user to ask about more than one cancer at once
    '''Look up the organizations conducting trials for one or
    more specific type of cancer inputted by user

    Args: cancerTypes: types of cancer, e.g. ["breast","lung"]'''
    orgDict={}
    for cancer in cancerTypes:#checks all cancers asked about
        try:
            if "breast" in cancer.lower():
                bresponse=requests.get(baseURL+breastURL)
                data=bresponse.json()
            elif "lung" in cancer.lower():
                lgresponse=requests.get(baseURL+lungURL)
                data=lgresponse.json()
            elif "prostate" in  cancer.lower():
                presponse=requests.get(baseURL+prostateURL)
                data=presponse.json()
            elif "leukemia" in cancer.lower():
                lkresponse=requests.get(baseURL+leukemiaURL)
                data=lkresponse.json()
            else:
                return "Try asking about breast, lung, prostate, or leukemia cancer."
        except:
            return "An error has occurred. Yikes!!"

        organizations=[]
        for org in data["studies"]:
            organizations.append(org["protocolSection"]["identificationModule"]["organization"]["fullName"])
        orgDict[cancer]=organizations
    return orgDict

def studyAbout(cancerType:str,orgName:str)->dict: #use brief summary key - create dict mapping title to summary
    '''Look up the summary for a study and cancer type out
    of breast, lung, prostate of cacner e.g. "breast"
          orgName: name of organization'''
    try:
        if "breast" in cancerType.lower():
            bresponse=requests.get(baseURL+breastURL)
            data=bresponse.json()
        elif "lung" in cancerType.lower():
            lgresponse=requests.get(baseURL+lungURL)
            data=lgresponse.json()
        elif "prostate" in  cancerType.lower():
            presponse=requests.get(baseURL+prostateURL)
            data=presponse.json()
        elif "leukemia" in cancerType.lower():
            lkresponse=requests.get(baseURL+leukemiaURL)
            data=lkresponse.json()
        else:
            return "Try asking about breast, lung, prostate, or leukemia cancer."
    except:
        return "An error has occurred. Yikes!!"
    sumDict={}
    for stuff in data["studies"]:
        if orgName.lower()in stuff["protocolSection"]["identificationModule"]["organization"]["fullName"].lower():
            dictTitle=stuff["protocolSection"]["identificationModule"]["briefTitle"]
            dictSummary=stuff["protocolSection"]["descriptionModule"]["briefSummary"]
            sumDict[dictTitle]=dictSummary
    return sumDict

# AI-assisted extra tool: finds recruiting cancer studies by location.
def find_recruiting_trials(
    cancer: str, location: str, limit: int = 5
) -> list:
    """Find recruiting clinical studies for a cancer type and location."""

    url = "https://clinicaltrials.gov/api/v2/studies"

    params = {
        "query.cond": cancer,
        "query.locn": location,
        "filter.overallStatus": "RECRUITING",
        "pageSize": max(1, min(limit, 20))
    }

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    results = []

    for study in data.get("studies", []):
        protocol = study["protocolSection"]
        identification = protocol["identificationModule"]
        design = protocol.get("designModule", {})

        trial_id = identification["nctId"]

        results.append({
            "Title": identification["briefTitle"],
            "Trial ID": trial_id,
            "Phase": design.get("phases", ["Not specified"]),
            "Location search": location,
            "Link": f"https://clinicaltrials.gov/study/{trial_id}"
        })

    return results


# AI-assisted extra tool: compares registered research activity
# for two treatment approaches.
def compare_treatment_research(
    cancer: str, treatment1: str, treatment2: str
) -> dict:
    """Compare study counts for two treatment searches for a cancer."""

    url = "https://clinicaltrials.gov/api/v2/studies"
    treatments = [treatment1, treatment2]
    results = {}

    for treatment in treatments:
        params = {
            "query.cond": cancer,
            "query.intr": treatment,
            "countTotal": "true",
            "pageSize": 1
        }

        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        results[treatment] = data["totalCount"]

    difference = abs(results[treatment1] - results[treatment2])

    return {
        "Cancer type": cancer,
        "Study counts": results,
        "Difference": difference,
        "Note": "Study counts do not indicate treatment effectiveness."
    }
def collect_tool_activity(result):
    """Collect actual tool calls and returns from the current agent run."""
    calls = []
    returns = []
    for message in result.new_messages():
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                calls.append({"tool": part.tool_name, "arguments": part.args_as_dict()})
            elif isinstance(part, ToolReturnPart):
                returns.append({"tool": part.tool_name, "data": part.content})
    return {"calls": calls, "returns": returns}


# AI-assisted display of tool names, arguments and returned data.
def show_tool_activity(activity):
    """Show the recorded activity in two tabs below the agent's answer."""
    steps_tab, results_tab = st.tabs(["Steps", "Results"])
    with steps_tab:
        if not activity["calls"]:
            st.info("No tools were called for this question.")
        for number, call in enumerate(activity["calls"], start=1):
            st.write(f"**Step {number}:** `{call['tool']}`")
            st.json(call["arguments"])
    with results_tab:
        if not activity["returns"]:
            st.info("No tool results were returned for this question.")
        for number, item in enumerate(activity["returns"], start=1):
            st.write(f"**Result {number}:** `{item['tool']}`")
            data = item["data"]
            if not data:
                st.info("The tool returned no matching data.")
            elif item["tool"] == "find_recruiting_trials" and isinstance(data, list):
                st.dataframe(data, hide_index=True)
            elif item["tool"] == "compare_treatment_research" and isinstance(data, dict) and "Study counts" in data:
                st.table([{"Treatment": name, "Study count": count}
                          for name, count in data["Study counts"].items()])
                st.write("Difference:", data["Difference"])
                st.caption(data["Note"])
            else:
                st.write(data)


# Your agent goes here:
agent=Agent(
    "google:gemini-3.5-flash-lite",
    instructions=(
    "You are a sensitive cancer chatbot for research and interest purposes"
    "Use the cancerStudies tool to lookup organizations conducting trials for a type of cancer"
    "Use the studyAbout tool to tell the user what a study is about and doing"
    "Use the find_recruiting_trials tool to find recuruiting clinical studies and their locations"
    "Use the compare_treatment_research tool to compare studies for two treatments"
    ),
    tools=[cancerStudies,studyAbout,find_recruiting_trials,compare_treatment_research]
    )
if "agent_memory" not in st.session_state:
    st.session_state["agent_memory"] = [] #checks for key
#repeat for agent_message_history
if "agent_message_history" not in st.session_state:
    st.session_state["agent_message_history"] = []
with st.chat_message("assistant"):
    st.write("Hello! What would you like to know about?")
for message in st.session_state["agent_message_history"]:#loop to show messages
    with st.chat_message(message["userType"]):
        st.write(message["inputInfo"])
        if "tool_activity" in message:
            show_tool_activity(message["tool_activity"])
prompt=st.chat_input("Type questions here:")#making input box 
if prompt:#==True: #user inputted something
    with st.chat_message("user"):#show the inputted thing
        st.write(prompt)    
    st.session_state["agent_message_history"].append({"userType":"user","inputInfo":prompt})#save as messages; not AI conversation in agent_memory
    with st.chat_message("assistant"):
        try:
            result = agent.run_sync(prompt, message_history=st.session_state["agent_memory"])
            st.write(result.output)#see Ai's message response
            st.session_state["agent_memory"] = result.all_messages()#whole conversation so far is saved/remembered
            activity = collect_tool_activity(result)
            st.session_state["agent_message_history"].append({
                "userType": "assistant", "inputInfo": result.output,
                "tool_activity": activity
            })
            show_tool_activity(activity)

        except Exception as e:
            st.error(f"An error occurred: {e}")


    
