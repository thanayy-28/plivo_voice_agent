# Plivo Voice AI Agent with Koyal as TTS

This is a phone bot I built on Plivo for my pre-joining project 1.

# Basic rundown:
Plivo calls my phone, and when I pick up, a Pipecat bot talks to me in a bidirectional <Stream>, and when I ask to speak to a human representative, it hands the call off in one of 3 ways:
1) New <Dial> method
2) Transfer API method
3) MultiParty Call method

The foundation of the code is from Pipecat's official Plivo outbound example, which I changed to use Groq, Koyal and the 3 handoff methods.

# Features:

1) Languages: 
English and Telugu

2) Barge-in: 
If I talk over the bot, it stops and clears its queued audio.
Pipecat detects my speech and the serializer sends Plivo a clearAudio event, which then clears the bot's queued audio.

3) Handoff: 
The LLM has a transfer_to_human function. 
A code checks if the caller actually asked for a person, then the selected handoff method executes.

4) Requirements:
   Python 3.11+,
   ngrok,
   A Plivo account and a rented phone number within it,
   Groq and Deepgram accounts with respective API keys,
   A second phone to act as the human agent (representative).

# Demo recording:
https://www.loom.com/share/467e9025940549ab9f5935e113ca153c

# Test notes:
In the notes.md file




