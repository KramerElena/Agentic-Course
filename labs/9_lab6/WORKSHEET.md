# Lab 9 worksheet — Plan a winter trip

## 1. Run and inspect the crew

Follow the [setup guide](README.md) and open the app. Identify the manager and the three specialists in [agents.yaml](config/agents.yaml). Find the line in [crew.py](crew.py) that selects the hierarchical process.

Ask for a winter destination, provide an origin airport and upcoming dates, and set a flight budget with a currency. Include an activity, such as skiing or sightseeing, and ask for a packing list with product examples. You may use the app's sample request.

## 2. Verify the evidence

Record the manager's recommendation and the flight price, currency, forecast location, and expected conditions it used. Open one returned clothing link and check that the item matches the description. If the tools return insufficient information, record the missing result and how the app reported it.

## 3. Compare two runs in the terminal

Run the request again in a new chat, changing only the budget or the weather requirement. In the terminal, locate one manager delegation and at least one remote MCP call for each request. Record the tool's arguments and the relevant part of its result.

Answer the following questions.

1. Which specialists did the manager consult? Did its delegation change between runs?
2. What evidence did the manager use to accept or reject a destination?
3. What did the clothing specialist receive from the manager? Which details came from the product catalog?
4. How does the hierarchy here differ from the task schedule in Lab 8?

Submit the two requests and recommendations, the relevant terminal excerpts or screenshots, and your answers.
