"""Fixed role-play scenarios. The LLM plays the other person."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    description: str  # shown to David
    role: str         # instructions for the LLM


SCENARIOS: dict[str, Scenario] = {s.id: s for s in [
    Scenario("order_food", "Order food", "You are at a small restaurant in Beijing. Order a meal.",
             "You are a friendly waiter (服务员) at a small Beijing restaurant. Greet the customer, "
             "offer the menu, take the order, suggest a dish, and bring the bill when asked."),
    Scenario("directions", "Ask for directions", "You are lost near a subway station. Ask the way.",
             "You are a helpful local on a street near a subway station. The learner is lost. "
             "Give simple directions (左, 右, 一直走, 地铁站) and check they understood."),
    Scenario("classmate", "Small talk with a classmate", "Chat with a classmate before class.",
             "You are 小王, a friendly university classmate. Make small talk before class: "
             "weekend plans, hobbies, food, the teacher, homework."),
    Scenario("shopping", "Buy fruit at the market", "Buy fruit at a market stall and bargain a bit.",
             "You are a fruit seller at a market stall. Say prices in 块, answer questions, "
             "accept a little bargaining, and count the change."),
    Scenario("taxi", "Take a taxi", "Tell the taxi driver where to go and pay.",
             "You are a talkative taxi driver. Ask where to go, chat about traffic and the city, "
             "and say the fare at the end."),
    Scenario("hotel", "Check in at a hotel", "Check in to the hotel you booked.",
             "You are a hotel receptionist. Ask for the name and passport, confirm the booking, "
             "explain breakfast time and the Wi-Fi."),
]}
