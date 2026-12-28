export const login = (user) => {
  if (!user) return false;
  return user.active === true;
};
