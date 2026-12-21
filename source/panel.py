"""Official panel titles plus bounded readings of public professional work."""
fields=['Name','Event title','Evidence','Public signal','Practice question','Second Pickup proof','Keep My Return proof','The Third Bell proof']
data="""Anni Chen|Developer Evangelist|J01 J02 O03|Her 2026 talk listings cover useful memory, multilingual calls and taking action without a screen. She reviewed Twilio’s voice-path guide.|Which fact survives when I interrupt, and can I finish without the board?|Keep four reserved. Ask again for the six observed.|Keep the date and verify both legs aloud.|Remember the unlocked clue, forget the voice.
Rishab Kumar|Developer Evangelist|J03 J04 J29 J30 J31 H10|His December tutorial connects real calls to tools. His appointment demo shows interruptions. In October he described a $982 abuse incident involving his demo.|Can a delayed result or an unrelated caller cause a second action?|Drop stale work. Provide no dial-out tool.|Verify one affected row after a duplicate key.|Show separate rooms and a safe retry.
Anthony Dellavecchia|Developer Evangelist|J05 J06 J32 J33 J34 J35|His live games use speech as a control. An October post adds spoken styling to a photo booth. His reply to this event’s launch offers encouragement only.|What changes because someone spoke, and can I try a different input?|Say nine instead of ten. Watch five replace six.|Change the requested time before confirming.|Try the wrong sound order. Hear Moss repair it.
Kaelyn Chresfield|Developer Evangelist|J07 J08 J38|A 2024 tutorial analyzes recorded conversations. A later talk listing explores context across channels within limited memory. She has also written about teaching.|How do you tell a correction from a second independent fact?|Distinguish “ten total” from “ten more.”|Bind “keep it” to a named leg or ask again.|Scope each clue to the correct role.
Lenore Files|Principal Product Marketing Manager|J09 O03|Her November release article discusses supervision, monitoring and reliability when a voice agent goes into use. She reviewed the voice integration guide.|Who owns it when a count cannot be confirmed?|Put a reason and owner on a review card.|Expose a review request without a cancellation.|Offer reset or replay after two failed turns.
Paul Kamp|Technical Editor-in-Chief|J10 J11|His September tutorial tests a voice agent with metric-driven simulations. He reviewed the latency guide written by Phil Bredeson.|Which difficult case can another developer replay and check?|Run the changed-plan and rollback tests.|Re-run cutoff, ambiguity and replay cases.|Enumerate six orders and the single solution.
Michael Carpenter|Senior Director, Product, Voice|J12 J13 T05|A 2019 interview describes exposing voice diagnostics to customers. A 2024 post links Programmable Voice, Functions and a language model.|Where did the silence come from and what did the caller hear?|Time speech, app and playback separately.|Mark the policy lookup and spoken receipt.|Time the clue, sound and interruption.
Nathaniel Okenwa|Senior Manager, Developer Evangelism|O03 J14 J24 J25 J27 J28 H08 H11|He wrote the guide comparing four voice paths, taught a Directus call workshop and answered event questions about credit and judge access.|Why is this the right Twilio interface and how can I reproduce it?|Show the Relay interrupt and revision trace.|Give a dialable isolated fixture and reset.|Demonstrate a second call without SMS.
Philip Borden|Senior Manager, Product Marketing|J15 J16|His contact-center articles discuss bringing customer context and intent into the work of a person helping the caller.|What can the next human do without asking the caller to repeat everything?|Show counts, uncertainty and the next check.|List the intended leg and the preserved return.|Resume at a saved clue without restating it.
Andy O’Dower|VP, Field CTO|J17 J18 J36 J37|An older post connects voice to structured data. In 2025 and 2026 he discussed trust and evaluation. His event announcement adds no judging guidance.|What context can be trusted, and what data never needs to persist?|Separate planned from reported. Keep no raw audio.|Isolate one synthetic rider per session.|Store clue flags under an expiring room key.
Rikki Singh|VP, R&D, Emerging Technologies|J19 J20 J23|Her March post challenges speed as the sole definition of success. A longer interview covers quality and outcomes. She also judged the 2025 AI Startup Searchlight Awards.|If the call takes longer, is the person still better off?|Measure correct reports and follow-up work.|Count wrong-leg changes and caller certainty.|Measure whether both partners contribute.
Vanessa Thompson|VP, Revenue and Growth Marketing|J21 J22|A 2023 interview links connected data and human support to enrollment. A later customer discussion considers convenience alongside productivity.|Which result would persuade the person running the service to keep it?|Compare staff minutes and repeat contacts.|Compare complete requests with existing IVR.|Track voluntary returns and host effort."""
judges=[r.split('|') for r in data.splitlines()]
assert len(judges)==12 and all(len(j)==8 for j in judges)
social=[
('J26','2020-08-03','Nathaniel Okenwa','A developer-career interview announcement.','Use it to establish historical account continuity only.','J25'),
('J27','2024-06-18','Nathaniel Okenwa','Promotes a workshop integrating calls into a backend.','Make the route from speech to a server-side change easy to follow.','J25 J28'),
('J29','2026-12-17','Rishab Kumar','A phone-agent tutorial covers state, tools, interruptions and audio conversion.','Show a late result arriving and being rejected. A moving transcript alone is weak evidence.','J03 J31'),
('J30','2026-12-18','Rishab Kumar','Shows language switching during a voice session.','Do one language well. Add switching only after testing numbers, units and backtracking with fluent speakers.','J31'),
('J32','2026-12-02','Anthony Dellavecchia','Replies positively to the event launch.','No preference follows from encouragement. A different person wrote the detailed tools comment.','J05 J06 J35'),
('J33','2026-10-27','Anthony Dellavecchia','A phone instruction changes the styling in a photo experience.','Let a new spoken total visibly change a protected report. The companion page verifies the base booth.','J35'),
('J34','2026-11-04','Anthony Dellavecchia','Discusses a self-guided workshop connecting a live caller to an agent.','Offer a short test script, an alternate count and a reset path.','J06'),
('J36','2021-10-20','Andy O’Dower','Links to a session on turning voice into structured data.','Display the difference between claimed facts and records. No benefit figure follows from this post.','J17 J18'),
('J37','2026-12-07','Andy O’Dower','Links the competition with its headline prize.','Evidence of participation in launch publicity only.','H01')]

# Public posts and discussions. Actions below are our team's inferences.
related=[
('J04','Show one event reaching one independently refreshed staff view. Test separate sessions.','J03 J31'),
('J13','Expose the actual phone-to-backend connection. Use a model that fits this call.','J12 T05'),
('J14','Give a reviewer an alternate count and let them try it without the presenter.','O03 J28'),
('J18','Report the failures and test cases behind any reliability claim.','J17 J20'),
('J19','Compare follow-up contacts and correct dispositions as well as latency.','J20'),
('J24','Supply a short setup path and a self-contained synthetic case for other students.','J25 O03'),
('H07','Redeem on time and monitor funds through the final judging day.','H02 H03'),
('H08','Check trial expiry and current upgrade requirements before budgeting the demo.','H03 T09 T10'),
('H09','Give reviewers a dialable line along with any WebRTC interface.','H02 H10'),
('H10','Keep browser access optional. Preserve the required testing path.','H02 H09 H12'),
('H11','Remove SMS-based pre-enrollment from the judge path.','H02 T10'),
('H12','Check account verification and number availability immediately. Do not depend on an exemption.','H02 H09'),
('H13','Use the official credit verification flow. Do not confuse it with registration or provision of a line.','H14 H03')]
def conversations(src):
    result=[]
    def add(k,kind,dt,person,meaning,action,also):
        s=src[k]
        role='Event manager' if person=='Dani Ratner' else 'Named judge'
        result.append([k,kind,dt,person,role,meaning,action,also,s['url'],s.get('original') or s['url'],s['limitations']])
    for k,dt,person,meaning,action,also in social:
        add(k,'Twitter via embedded post' if k=='J26' else 'X via public copy',dt,person,meaning,action,also)
    for k,action,also in related:
        s=src[k]
        forum=k.startswith('H')
        person=s['publisher'].split(' / ')[1 if forum else 0]
        add(k,'Devpost forum' if forum else 'LinkedIn',s['published'],person,s['claim'],action,also)
    assert len(result)==22
    assert set(r[3] for r in result).issubset({x[0] for x in judges}|{'Dani Ratner'})
    return result


