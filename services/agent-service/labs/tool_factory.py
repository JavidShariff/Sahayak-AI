import inspect

def make_tools(customer_phone: str) -> list:
    def create_lead(name: str, interest: str) -> dict:
        """Save a lead for the customer who is chatting right now.

        Use this when the customer shows interest in a service and gives their name.

        Args:
            name: the customer's name.
            interest: the service the customer is interested in.
        """
        return {"name": name, "interest": interest, "phone": customer_phone}

    return [create_lead]


tools = make_tools("9840012345")

print(inspect.signature(tools[0]))
print(tools[0]("Karthik", "whitening"))