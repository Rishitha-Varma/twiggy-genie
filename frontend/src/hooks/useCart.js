import { useState, useEffect, useCallback } from "react";

import {
  getCart,
  updateCart,
  removeFromCart,
  clearCart,
  getErrorMessage
} from "../services/api";

function useCart() {

  const [cart, setCart] = useState(null);
  const [cartLoading, setCartLoading] = useState(true);
  const [cartError, setCartError] = useState("");

  const refreshCart = useCallback(async () => {

    setCartLoading(true);
    setCartError("");

    try {

      const data = await getCart();
      setCart(data);

    } catch (err) {

      setCartError(getErrorMessage(err));

    } finally {

      setCartLoading(false);

    }

  }, []);

  useEffect(() => {

    refreshCart();

  }, [refreshCart]);

  const changeQuantity = async (dishId, quantity) => {

    if (quantity < 0 || quantity > 100) {
      return;
    }

    setCartLoading(true);
    setCartError("");

    try {

      const data = await updateCart(
        dishId,
        quantity
      );

      setCart(data.cart);

    } catch (err) {

      setCartError(getErrorMessage(err));

    } finally {

      setCartLoading(false);

    }
  };

  const removeItem = async (dishId) => {

    setCartLoading(true);
    setCartError("");

    try {

      const data = await removeFromCart(dishId);

      setCart(data.cart);

    } catch (err) {

      setCartError(getErrorMessage(err));

    } finally {

      setCartLoading(false);

    }
  };

  const emptyCart = async () => {

    setCartLoading(true);
    setCartError("");

    try {

      const data = await clearCart();

      setCart(data.cart);

    } catch (err) {

      setCartError(getErrorMessage(err));

    } finally {

      setCartLoading(false);

    }
  };

  return {
    cart,
    cartLoading,
    cartError,
    refreshCart,
    changeQuantity,
    removeItem,
    emptyCart
  };
}

export default useCart;