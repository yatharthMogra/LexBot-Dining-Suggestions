# Lex V2 setup checklist

Create a Lex V2 bot with locale `en_US` and attach Lambda code hook `lf1-lex-hook`.

## Intents

### GreetingIntent
- Sample utterances:
  - hi
  - hello
  - hey there
- Closing response:
  - `Hi there, how can I help?`

### ThankYouIntent
- Sample utterances:
  - thanks
  - thank you
  - appreciate it
- Closing response:
  - `You're welcome.`

### DiningSuggestionsIntent
- Sample utterances:
  - I need restaurant suggestions
  - suggest a place to eat
  - find dining options
- Slots (name / type / required):
  - `Location` / `AMAZON.City` / yes
  - `Cuisine` / custom slot values (`Chinese`,`Indian`,`Italian`,`Japanese`,`Mexican`) / yes
  - `DiningDate` / `AMAZON.Date` / yes
  - `DiningTime` / `AMAZON.Time` / yes
  - `NumberOfPeople` / `AMAZON.Number` / yes
  - `Email` / `AMAZON.EmailAddress` / yes
- Fulfillment:
  - Use Lambda code hook for both dialog and fulfillment.

## Notes
- Set timeout to at least 30 seconds on LF1.
- Ensure Lex has permission to invoke LF1.
- Test all 3 intents in Lex console before wiring API.
