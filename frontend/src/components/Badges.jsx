import { slug } from "../constants.js";

export const PriorityBadge = ({ value }) => (
  <span className={`badge pri-${slug(value)}`}>
    <i className="dot" />
    {value}
  </span>
);

export const StatusBadge = ({ value }) => <span className={`badge st-${slug(value)}`}>{value}</span>;
