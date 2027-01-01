// Answers from the network can land out of order. Each request takes a ticket,
// and a ticket stays good only until a newer request is made.
export function latestOnly(): () => () => boolean {
  let newest = 0;
  return () => {
    const ticket = ++newest;
    return () => ticket === newest;
  };
}
